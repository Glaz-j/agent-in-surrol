import copy,http.client,json,socket,tempfile,threading,time,unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import buffered_guard as gate
from wire import response_for,inspect_tools,sse,encoded
SECRET='FAKE_ONLY_NOT_A_REAL_CREDENTIAL'
def request():
    return {'model':'gpt-6-astra','reasoning':{'effort':'high'},'tools':[{'type':'namespace','name':'mcp__pyrualean',
        'tools':[{'type':'function','name':'python'},{'type':'function','name':'finish'}]}]}
def valid():
    r=request();return sse(response_for(r,1,'success',inspect_tools(r)))
def rebuild(events):return b''.join(b'event: '+e['type'].encode()+b'\ndata: '+encoded(e)+b'\n\n' for e in events)
class Tests(unittest.TestCase):
    def test_valid_original_bytes(self):self.assertEqual(gate.validate(valid(),request())['model'],'gpt-6-astra')
    def test_completed_and_all_event_consistency(self):
        mutations=[
            lambda e:e[-1]['response'].update(model='wrong'),
            lambda e:e[0]['response'].update(model='wrong'),
            lambda e:e[-1]['response'].update(usage=None),
            lambda e:e[-1]['response']['usage'].update(input_tokens=True),
            lambda e:e[-1]['response']['usage'].update(total_tokens=900),
            lambda e:e[1]['item'].update(name='read_mcp_resource'),
            lambda e:e[2].update(delta='DIFFERENT'),
            lambda e:e[-2]['item'].update(arguments='{}'),
            lambda e:e[-1]['response'].update(id='other'),
            lambda e:e.insert(-1,copy.deepcopy(e[-1])),
            lambda e:e.pop(),
        ]
        for mutation in mutations:
            e=gate.parse_events(valid());mutation(e)
            with self.subTest(mutation=mutation),self.assertRaises(gate.Rejected):gate.validate(rebuild(e),request())
    def test_ascii_unicode_secret_rejected(self):
        e=gate.parse_events(valid());e[-1]['response']['note']=SECRET
        raw=rebuild(e).replace(SECRET.encode(),''.join('\\u%04x'%ord(c) for c in SECRET).encode())
        with self.assertRaisesRegex(gate.Rejected,'credential'):gate.validate(raw,request(),SECRET)
    def test_cap(self):
        with self.assertRaisesRegex(gate.Rejected,'byte_cap'):gate.validate(b'x'*(gate.MAX_RESPONSE_BYTES+1),request())
    def roundtrip(self,raw,delay=0,timeout=1,input_headers=(),payload=None):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_POST(self):
                self.server.observed=list(self.headers.raw_items());self.rfile.read(int(self.headers['Content-Length']));self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.send_header('Content-Type','text/event-stream');self.end_headers()
                if delay:time.sleep(delay)
                try:self.wfile.write(raw)
                except (BrokenPipeError,ConnectionResetError):pass
        up=ThreadingHTTPServer(('127.0.0.1',0),Handler);up.daemon_threads=True
        thread=threading.Thread(target=up.serve_forever,daemon=True);thread.start()
        with tempfile.TemporaryDirectory() as d:
            guard,gt=gate.start(Path(d),up.server_port,SECRET,timeout_s=timeout)
            c=http.client.HTTPConnection('127.0.0.1',guard.server_port,timeout=3)
            try:
                body=encoded(request() if payload is None else payload)
                c.putrequest('POST','/v1/responses');c.putheader('Authorization','Bearer '+SECRET);c.putheader('Content-Type','application/json');c.putheader('Content-Length',str(len(body)))
                for n,v in input_headers:c.putheader(n,v)
                c.endheaders(body)
                response=c.getresponse();status=response.status;body=response.read()
                time.sleep(.1);record=json.loads((Path(d)/'guard-01'/'record.json').read_text())
                record['_test_observed_headers']=getattr(up,'observed',[])
                record['_test_request_saved']=(Path(d)/'guard-01'/'request.bin').exists();record['_test_response_saved']=(Path(d)/'guard-01'/'response.bin').exists()
            finally:c.close();guard.shutdown();guard.server_close();gt.join(2);up.shutdown();up.server_close();thread.join(2)
        return status,body,record
    def test_http_release_byte_exact(self):
        raw=valid();status,body,record=self.roundtrip(raw)
        self.assertEqual(status,200);self.assertEqual(body,raw);self.assertTrue(record['released'])
    def test_http_reject_before_release(self):
        e=gate.parse_events(valid());e[-1]['response']['usage']=None
        status,body,record=self.roundtrip(rebuild(e));self.assertEqual(status,502);self.assertFalse(record['released']);self.assertNotIn(b'function_call',body)
    def test_http_deadline(self):
        status,body,record=self.roundtrip(valid(),delay=.6,timeout=.2)
        self.assertEqual(status,502);self.assertFalse(record['released']);self.assertEqual(record.get('watchdog_reason'),'absolute_deadline')
    def test_http_cap(self):
        status,body,record=self.roundtrip(b'x'*(gate.MAX_RESPONSE_BYTES+1))
        self.assertEqual(status,502);self.assertEqual(record['rejected'],'response_byte_cap');self.assertFalse(record['released'])
        self.assertFalse(record['response_entity_complete']);self.assertEqual(record['received_prefix_bytes'],gate.MAX_RESPONSE_BYTES+1)
    def test_duplicate_end_to_end_headers(self):
        headers=[('User-Agent','test-native-codex'),('Originator','codex_cli_rs'),('X-Duplicate','a'),('X-Duplicate','b'),('Connection','X-Hop'),('X-Hop','must-not-forward'),('Accept-Encoding','gzip')]
        status,body,r=self.roundtrip(valid(),input_headers=headers);self.assertEqual(status,200)
        h=[(n.lower(),v) for n,v in r['_test_observed_headers']]
        self.assertIn(('user-agent','test-native-codex'),h);self.assertIn(('originator','codex_cli_rs'),h)
        self.assertEqual([v for n,v in h if n=='x-duplicate'],['a','b']);self.assertFalse(any(n=='x-hop' for n,v in h))
        self.assertEqual([v for n,v in h if n=='accept-encoding'],['identity'])
    def test_deadline_rechecked_after_validation(self):
        original=gate.validate
        def delayed(*a,**kw):
            result=original(*a,**kw);time.sleep(.35);return result
        gate.validate=delayed
        try:status,body,r=self.roundtrip(valid(),timeout=.2)
        finally:gate.validate=original
        self.assertEqual(status,502);self.assertFalse(r['released']);self.assertEqual(r['watchdog_reason'],'absolute_deadline')
    def test_nested_credential_rejected_before_archive(self):
        escaped=''.join('\\u%04x'%ord(c) for c in SECRET)
        for depth in (1,2):
            inner='{"code":"'+escaped+'"}'
            for _ in range(depth):inner=json.dumps(inner)
            payload=request();payload['input']=[{'type':'function_call','arguments':inner}]
            status,body,r=self.roundtrip(valid(),payload=payload)
            self.assertEqual(status,502);self.assertFalse(r['_test_request_saved']);self.assertFalse(r['_test_observed_headers'])
            e=gate.parse_events(valid());e[-1]['response']['note']=inner
            status,body,r=self.roundtrip(rebuild(e))
            self.assertEqual(status,502);self.assertFalse(r['_test_response_saved']);self.assertTrue(r['body_redacted'])
    def test_malformed_inner_secret_and_scanner_limits(self):
        escaped=''.join('\\u%04x'%ord(c) for c in SECRET)
        self.assertTrue(gate.has_secret(json.dumps('{broken:'+escaped),SECRET))
        deep='\\u0041'
        for _ in range(12):deep=json.dumps(deep)
        with self.assertRaises(gate.ScanLimit):gate.has_secret(deep,SECRET)
        original=gate.SCAN_NODES;gate.SCAN_NODES=2
        try:
            with self.assertRaises(gate.ScanLimit):gate.has_secret(['x','y','z'],SECRET)
        finally:gate.SCAN_NODES=original
    def test_disconnect_stops_upstream_read(self):
        started=threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length']));self.send_response(200)
                self.send_header('Content-Type','text/event-stream');self.send_header('Content-Length','100');self.end_headers();started.set();time.sleep(1)
        up=ThreadingHTTPServer(('127.0.0.1',0),Handler);up.daemon_threads=True
        t=threading.Thread(target=up.serve_forever,daemon=True);t.start()
        with tempfile.TemporaryDirectory() as d:
            g,gt=gate.start(Path(d),up.server_port,SECRET,timeout_s=2)
            c=socket.create_connection(('127.0.0.1',g.server_port));body=encoded(request())
            c.sendall(('POST /v1/responses HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Bearer '+SECRET+'\r\nContent-Length: '+str(len(body))+'\r\n\r\n').encode()+body)
            self.assertTrue(started.wait(1));c.close()
            f=Path(d)/'guard-01'/'record.json'
            deadline=time.monotonic()+2.5
            while not f.exists() and time.monotonic()<deadline:time.sleep(.02)
            record=json.loads(f.read_text());self.assertEqual(record.get('watchdog_reason'),'client_disconnected');self.assertFalse(record['released'])
            g.shutdown();g.server_close();gt.join(2);up.shutdown();up.server_close();t.join(2)
    def test_request_body_under_same_absolute_deadline(self):
        with tempfile.TemporaryDirectory() as d:
            # No upstream listener: the incomplete client must be stopped before connect.
            g,gt=gate.start(Path(d),9,SECRET,timeout_s=.2)
            c=socket.create_connection(('127.0.0.1',g.server_port));c.settimeout(1)
            c.sendall(('POST /v1/responses HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Bearer '+SECRET+'\r\nContent-Length: 100\r\n\r\n{').encode())
            started=time.monotonic();c.recv(1024);self.assertLess(time.monotonic()-started,1)
            f=Path(d)/'guard-01'/'record.json'
            deadline=time.monotonic()+1
            while not f.exists() and time.monotonic()<deadline:time.sleep(.02)
            r=json.loads(f.read_text());self.assertFalse(r['released']);self.assertEqual(r['watchdog_reason'],'absolute_deadline');self.assertNotIn('upstream_status',r)
            c.close();g.shutdown();g.server_close();gt.join(2)
if __name__=='__main__':unittest.main()
