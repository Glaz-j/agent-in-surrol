"""Bounded, loopback-only Responses guard. Validation precedes every downstream byte.

This changes transport latency: an entire HTTP entity is buffered through EOF.
No API is invoked by importing this module. Callers own credentials and lifecycle.
"""
from __future__ import annotations
import hashlib,http.client,json,re,select,socket,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from wire import encoded,inspect_tools,save

MAX_REQUEST_BYTES=4*1024**2
MAX_RESPONSE_BYTES=16*1024**2
MODEL='gpt-6-astra'

class Rejected(ValueError):pass
class ScanLimit(Rejected):pass

def strict_json(raw):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise Rejected('duplicate_json_key')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Rejected('invalid_number')))

ESCAPE=re.compile(r'\\(?:u[0-9a-fA-F]{4}|["\\/bfnrt])')
SCAN_LAYERS=8
SCAN_CHARS=64*1024**2
SCAN_NODES=100000

def has_secret(value,secret):
    """Bounded normalization, including malformed inner JSON; limits fail closed."""
    if not secret:return False
    pending=[value];nodes=0;chars=0
    while pending:
        item=pending.pop();nodes+=1
        if nodes>SCAN_NODES:raise ScanLimit('secret_scan_node_limit')
        if isinstance(item,dict):pending.extend(item.keys());pending.extend(item.values());continue
        if isinstance(item,list):pending.extend(item);continue
        if isinstance(item,bytes):item=item.decode('utf-8','replace')
        if not isinstance(item,str):continue
        for depth in range(SCAN_LAYERS+1):
            chars+=len(item)
            if chars>SCAN_CHARS:raise ScanLimit('secret_scan_character_limit')
            if secret in item:return True
            normalized=ESCAPE.sub(lambda m:json.loads('"'+m.group()+'"'),item)
            if normalized==item:break
            if depth==SCAN_LAYERS:raise ScanLimit('secret_scan_depth_limit')
            item=normalized
    return False

def raw_has_secret(raw,secret):return has_secret(raw,secret)

HOP={'connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailer','transfer-encoding','upgrade','proxy-connection'}
AUDIT_HEADERS={'user-agent','originator','accept','accept-encoding','content-type','openai-beta','x-request-id','x-client-request-id','x-codex-originator'}
def forwarded_headers(items,*,request=False):
    blocked=set(HOP)|{'host','content-length','authorization'}
    for name,value in items:
        if name.lower() in ('connection','proxy-connection'):blocked.update(x.strip().lower() for x in value.split(','))
    if request:blocked.update({'accept-encoding','expect'})
    return [(n,v) for n,v in items if n.lower() not in blocked]

def audit_headers(items,secret):
    out=[]
    for n,v in items:
        if n.lower() in AUDIT_HEADERS:
            try:redacted=has_secret(v,secret)
            except ScanLimit:redacted=True
            out.append([n,'<redacted>' if redacted else v])
    return out

def parse_events(raw):
    try:text=raw.decode('utf-8')
    except UnicodeDecodeError as e:raise Rejected('sse_not_utf8') from e
    events=[];sentinel=False
    for block in text.replace('\r\n','\n').split('\n\n'):
        if not block.strip():continue
        fields={};data=[]
        for line in block.splitlines():
            if not line or line.startswith(':'):continue
            key,sep,value=line.partition(':')
            if not sep:raise Rejected('malformed_sse_field')
            value=value[1:] if value.startswith(' ') else value
            if key=='data':data.append(value)
            elif key=='event':
                if key in fields:raise Rejected('duplicate_sse_event')
                fields[key]=value
            elif key not in ('id','retry'):raise Rejected('unknown_sse_field')
        if not data:continue
        body='\n'.join(data)
        if body=='[DONE]':
            if sentinel:raise Rejected('duplicate_done_sentinel')
            sentinel=True;continue
        if sentinel:raise Rejected('event_after_done_sentinel')
        try:event=strict_json(body)
        except (ValueError,TypeError) as e:raise Rejected('malformed_sse_json') from e
        if not isinstance(event,dict) or fields.get('event',event.get('type'))!=event.get('type'):raise Rejected('sse_event_type_mismatch')
        events.append(event)
    return events

def validate(raw,request,secret='',*,offline_tool_names=None):
    if len(raw)>MAX_RESPONSE_BYTES:raise Rejected('response_byte_cap')
    events=parse_events(raw)
    if not events or events[-1].get('type')!='response.completed':raise Rejected('missing_final_completed')
    if sum(e.get('type')=='response.completed' for e in events)!=1:raise Rejected('duplicate_completed')
    if sum(e.get('type')=='response.created' for e in events)!=1:raise Rejected('duplicate_created')
    if events[0].get('type')!='response.created':raise Rejected('missing_first_created')
    allowed=inspect_tools(request)['native'] if offline_tool_names is None else {}
    names={(v.get('namespace'),v['name']) for v in allowed.values()} if offline_tool_names is None else set(offline_tool_names)
    response_id=None;sequence=None;added={};done={};deltas={};arg_done={};texts={};text_done={};content_done={}
    known={'response.created','response.in_progress','response.metadata','response.completed','response.output_item.added','response.output_item.done',
        'response.function_call_arguments.delta','response.function_call_arguments.done','response.content_part.added','response.content_part.done',
        'response.output_text.delta','response.output_text.done','response.reasoning_summary_part.added','response.reasoning_summary_part.done',
        'response.reasoning_summary_text.delta','response.reasoning_summary_text.done','response.reasoning_text.delta','response.reasoning_text.done',
        'response.refusal.delta','response.refusal.done'}
    for event in events:
        if has_secret(event,secret):raise Rejected('credential_in_response')
        if event.get('model') not in (None,MODEL):raise Rejected('event_model_mismatch')
        kind=event.get('type')
        if kind not in known:raise Rejected('unexpected_sse_event')
        if 'sequence_number' in event:
            n=event['sequence_number']
            if type(n) is not int or (sequence is not None and n!=sequence+1):raise Rejected('sequence_discontinuity')
            sequence=n
        response=event.get('response')
        if response is not None:
            if not isinstance(response,dict) or not isinstance(response.get('id'),str):raise Rejected('invalid_response_object')
            if response_id is None:response_id=response['id']
            if response['id']!=response_id:raise Rejected('response_id_changed')
            if response.get('model') not in (None,MODEL):raise Rejected('response_model_mismatch')
        if 'response_id' in event and event['response_id']!=response_id:raise Rejected('event_response_id_mismatch')
        if kind=='response.output_item.added':
            i=event.get('output_index');item=event.get('item',{})
            if type(i) is not int or i!=len(added) or not isinstance(item,dict) or not isinstance(item.get('id'),str):raise Rejected('bad_output_added')
            if item.get('type') not in ('function_call','message','reasoning'):raise Rejected('unapproved_output_item')
            if item.get('type')=='function_call' and (item.get('namespace'),item.get('name')) not in names:raise Rejected('unapproved_function_call')
            if item.get('type')=='function_call' and item.get('arguments') not in (None,''):raise Rejected('nonempty_initial_arguments')
            added[i]=item
        elif 'output_index' in event:
            i=event['output_index'];item=added.get(i)
            if item is None:raise Rejected('output_before_added')
            if i in done:raise Rejected('output_event_after_done')
            if 'item_id' in event and event['item_id']!=item['id']:raise Rejected('item_id_mismatch')
            if kind=='response.output_item.done':
                value=event.get('item',{})
                if i in done:raise Rejected('duplicate_output_done')
                if any(value.get(k)!=item.get(k) for k in ('id','type','name','namespace','call_id','role')):raise Rejected('item_identity_changed')
                done[i]=value
            elif kind.startswith('response.function_call_arguments.'):
                if item.get('type')!='function_call':raise Rejected('arguments_for_nonfunction')
                if kind.endswith('.delta'):deltas.setdefault(i,[]).append(event.get('delta'))
                else:
                    if i in arg_done:raise Rejected('duplicate_arguments_done')
                    arg_done[i]=event.get('arguments')
            elif kind.startswith('response.output_text.'):
                key=(i,event.get('content_index'))
                if kind.endswith('.delta'):texts.setdefault(key,[]).append(event.get('delta'))
                else:text_done[key]=event.get('text')
            elif kind=='response.content_part.done':
                key=(i,event.get('content_index'))
                if key in content_done:raise Rejected('duplicate_content_done')
                content_done[key]=event.get('part')
    final=events[-1]['response']
    if final.get('model')!=MODEL or final.get('status')!='completed':raise Rejected('bad_completed_model_or_status')
    outputs=final.get('output')
    if not isinstance(outputs,list) or len(outputs)!=len(added) or set(done)!=set(added):raise Rejected('incomplete_output_items')
    if len({i.get('id') for i in outputs})!=len(outputs):raise Rejected('duplicate_output_id')
    call_ids=[]
    for i,item in enumerate(outputs):
        if done[i]!=item:raise Rejected('completed_output_differs_from_done')
        if item.get('type')=='function_call':
            args=item.get('arguments');cid=item.get('call_id')
            if not isinstance(cid,str) or not cid:raise Rejected('missing_call_id')
            call_ids.append(cid)
            if not isinstance(args,str) or arg_done.get(i)!=args:raise Rejected('arguments_done_mismatch')
            if i in deltas and (not all(isinstance(x,str) for x in deltas[i]) or ''.join(deltas[i])!=args):raise Rejected('argument_delta_mismatch')
            try:value=strict_json(args)
            except ValueError as e:raise Rejected('invalid_function_arguments_json') from e
            if not isinstance(value,dict):raise Rejected('function_arguments_not_object')
            if has_secret(value,secret):raise Rejected('credential_in_arguments')
    if len(set(call_ids))!=len(call_ids):raise Rejected('duplicate_call_id')
    for key,parts in texts.items():
        if not all(isinstance(x,str) for x in parts) or ''.join(parts)!=text_done.get(key):raise Rejected('text_delta_mismatch')
    for (i,j),text in text_done.items():
        content=outputs[i].get('content',[])
        if type(j) is not int or not 0<=j<len(content) or content[j].get('text')!=text:raise Rejected('completed_text_mismatch')
    for (i,j),part in content_done.items():
        content=outputs[i].get('content',[])
        if type(j) is not int or not 0<=j<len(content) or content[j]!=part:raise Rejected('completed_content_mismatch')
    usage=final.get('usage')
    if not isinstance(usage,dict):raise Rejected('missing_usage')
    if not all(type(usage.get(k)) is int and usage[k]>=0 for k in ('input_tokens','output_tokens','total_tokens')):raise Rejected('invalid_usage_integer')
    if usage['total_tokens']!=usage['input_tokens']+usage['output_tokens']:raise Rejected('usage_total_mismatch')
    for field,key,total in [('input_tokens_details','cached_tokens','input_tokens'),('output_tokens_details','reasoning_tokens','output_tokens')]:
        detail=usage.get(field)
        if detail is not None:
            if not isinstance(detail,dict):raise Rejected('invalid_usage_detail')
            value=detail.get(key)
            if value is not None and (type(value) is not int or value<0 or value>usage[total]):raise Rejected('invalid_usage_detail_integer')
    return {'response_id':response_id,'model':final['model'],'usage':usage,'events':len(events),'output_items':len(outputs)}

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def setup(self):
        super().setup();self.connected_monotonic=time.monotonic()
        def close_headers():
            try:self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:pass
        self.header_timer=threading.Timer(self.server.timeout_s,close_headers);self.header_timer.daemon=True;self.header_timer.start()
    def finish(self):
        self.header_timer.cancel();super().finish()
    def log_message(self,*args):pass
    def answer(self,status,raw,ctype='application/json',headers=()):
        self.send_response_only(status)
        if not any(n.lower()=='content-type' for n,v in headers):self.send_header('Content-Type',ctype)
        for n,v in headers:self.send_header(n,v)
        self.send_header('Content-Length',str(len(raw)));self.send_header('Connection','close');self.end_headers();self.wfile.write(raw);self.wfile.flush();self.close_connection=True
    def do_POST(self):
        with self.server.lock:
            index=len(self.server.state['requests'])+1
            record={'index':index,'released':False,'time_unix':time.time()};self.server.state['requests'].append(record)
        out=self.server.root/f'guard-{index:02d}';out.mkdir()
        raw=None;conn=None;upstream_socket=None;stop=threading.Event();monitor=None
        deadline=self.connected_monotonic+self.server.timeout_s
        def current_stop():
            if time.monotonic()>=deadline:return 'absolute_deadline'
            try:
                if select.select([self.connection],[],[],0)[0] and self.connection.recv(1,socket.MSG_PEEK)==b'':return 'client_disconnected'
            except OSError:return 'client_disconnected'
            return record.get('watchdog_reason')
        def check_stop():
            reason=current_stop()
            if reason:record['watchdog_reason']=reason;raise Rejected(reason)
        def watch():
            while not stop.wait(.025):
                reason=current_stop()
                if reason:
                    record['watchdog_reason']=reason
                    target=upstream_socket if upstream_socket is not None else self.connection
                    try:target.shutdown(socket.SHUT_RDWR)
                    except OSError:pass
                    return
        monitor=threading.Thread(target=watch,daemon=True);monitor.start()
        self.header_timer.cancel()
        try:
            if self.path!='/v1/responses':raise Rejected('route_not_allowed')
            if index>self.server.attempt_cap:raise Rejected('attempt_cap')
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length') or [])!=1:raise Rejected('invalid_request_framing')
            n=int(self.headers['Content-Length'])
            if n<0 or n>MAX_REQUEST_BYTES:raise Rejected('request_byte_cap')
            if self.headers.get('Content-Encoding','identity')!='identity':raise Rejected('request_encoding')
            if len(self.headers.get_all('Authorization') or [])!=1 or self.headers.get('Authorization')!='Bearer '+self.server.credential:raise Rejected('credential_mismatch')
            self.connection.settimeout(self.server.timeout_s+1)
            body=self.rfile.read(n)
            check_stop()
            if len(body)!=n:raise Rejected('short_request_body')
            record.update(request_sha256=hashlib.sha256(body).hexdigest(),request_bytes=len(body))
            if raw_has_secret(body,self.server.credential):raise Rejected('credential_in_request')
            request=strict_json(body)
            if raw_has_secret(body,self.server.credential) or has_secret(request,self.server.credential):raise Rejected('credential_in_request')
            save(out/'request.bin',body)
            if request.get('model')!=MODEL or request.get('reasoning',{}).get('effort')!='high':raise Rejected('request_model_reasoning')
            inspect_tools(request)
            check_stop()
            conn=http.client.HTTPConnection('127.0.0.1',self.server.upstream_port,timeout=min(5,max(.001,deadline-time.monotonic())));conn.connect()
            upstream_socket=conn.sock;upstream_socket.settimeout(self.server.timeout_s+1)
            original=list(self.headers.raw_items());headers=forwarded_headers(original,request=True)
            record['request_headers_allowlist']=audit_headers(original,self.server.credential)
            if any(has_secret(v,self.server.credential) for n,v in headers):raise Rejected('credential_in_request_header')
            record['header_transform']={'host':'loopback upstream','authorization':'provided credential; never logged',
                'content_length':'recomputed from identical bytes','accept_encoding':'forced identity','hop_headers':'removed including Connection nominees'}
            conn.putrequest('POST','/v1/responses',skip_host=True,skip_accept_encoding=True)
            for n,v in headers:conn.putheader(n,v)
            conn.putheader('Host','127.0.0.1:'+str(self.server.upstream_port));conn.putheader('Authorization','Bearer '+self.server.credential)
            conn.putheader('Content-Length',str(len(body)));conn.putheader('Accept-Encoding','identity');conn.endheaders(body)
            response=conn.getresponse();record['upstream_status']=response.status
            response_headers=list(response.getheaders());record['response_headers_allowlist']=audit_headers(response_headers,self.server.credential)
            downstream_headers=forwarded_headers(response_headers)
            if any(has_secret(v,self.server.credential) for n,v in downstream_headers):raise Rejected('credential_in_response_header')
            if response.getheader('Content-Encoding','identity')!='identity':raise Rejected('response_encoding')
            if response.status==200 and response.getheader('Content-Type','').split(';')[0].strip().lower()!='text/event-stream':raise Rejected('response_content_type')
            chunks=[];size=0;prefix_hash=hashlib.sha256();record['response_entity_complete']=False
            while True:
                chunk=response.read1(min(65536,MAX_RESPONSE_BYTES+1-size))
                if not chunk:break
                chunks.append(chunk);size+=len(chunk);prefix_hash.update(chunk)
                record['received_prefix_bytes']=size;record['received_prefix_sha256']=prefix_hash.hexdigest()
                if size>MAX_RESPONSE_BYTES:raise Rejected('response_byte_cap')
            raw=b''.join(chunks);record.update(response_bytes=len(raw),response_sha256=hashlib.sha256(raw).hexdigest())
            check_stop()
            if response.length not in (0,None):raise Rejected('short_upstream_http_entity')
            record['response_entity_complete']=True;record['eof_received_unix']=time.time()
            if response.status!=200:
                # Non-200 response is never misrepresented as a successful stream.
                if raw_has_secret(raw,self.server.credential):raise Rejected('credential_in_response')
                try:
                    if has_secret(strict_json(raw),self.server.credential):raise Rejected('credential_in_response')
                except json.JSONDecodeError:pass
                save(out/'response.bin',raw);record['rejected']='upstream_http_'+str(response.status)
                check_stop();self.answer(response.status,raw,headers=downstream_headers);return
            if raw_has_secret(raw,self.server.credential):raise Rejected('credential_in_response')
            record['validation']=validate(raw,request,self.server.credential)
            save(out/'response.bin',raw)
            check_stop()
            record['release_started_unix']=time.time();record['released_sha256']=hashlib.sha256(raw).hexdigest()
            self.answer(200,raw,'text/event-stream',downstream_headers)
            record['released']=True
        except Exception as exc:
            record['rejected']=str(exc) if isinstance(exc,Rejected) else type(exc).__name__
            if raw is not None:
                record.setdefault('response_sha256',hashlib.sha256(raw).hexdigest());record.setdefault('response_bytes',len(raw))
                try:secret=raw_has_secret(raw,self.server.credential)
                except ScanLimit:secret=True;record['archive_scan_limit']=True
                if secret:record['body_redacted']=True
                elif not (out/'response.bin').exists():save(out/'response.bin',raw)
            try:self.answer(502,b'{"error":{"message":"Response rejected before downstream release"}}')
            except OSError:pass
        finally:
            stop.set()
            if conn is not None:conn.close()
            if monitor is not None:monitor.join(1)
            record['finished_unix']=time.time();save(out/'record.json',encoded(record))
    def do_GET(self):self.answer(404,b'{}')

def start(root:Path,upstream_port:int,credential:str,timeout_s=10,attempt_cap=6):
    if not 0<upstream_port<65536 or not 0<timeout_s<=180:raise ValueError('invalid_guard_settings')
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.daemon_threads=True
    server.root=root;server.upstream_port=upstream_port;server.credential=credential;server.timeout_s=timeout_s;server.attempt_cap=attempt_cap
    server.state={'requests':[],'buffering':'complete HTTP entity through EOF before original byte release'};server.lock=threading.Lock()
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();return server,thread
