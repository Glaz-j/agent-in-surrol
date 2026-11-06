"""Local-only Responses fixtures. No forwarder or real-token path exists."""
from __future__ import annotations
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import json
from pathlib import Path
import threading
import time

MODEL = 'gpt-6-astra'
EXTRAS = {'list_mcp_resources', 'list_mcp_resource_templates', 'read_mcp_resource', 'request_user_input'}
CODE_ONE = "marker = 40 + 2\nprint('NATIVE_MARKER', marker)"
CODE_TWO = "assert marker == 42\nstate = robo.state()\nmove = robo.move_to([0.2, 0.3, 0.4], gripper=1, max_steps=1)\nprint('PERSIST_OK', marker, repr(state), repr(move))"


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()


def save(path, raw):
    with Path(path).open('xb') as f:
        f.write(raw)


def leaves(items, namespace=None):
    result = []
    for item in items:
        kind = item.get('type')
        if kind == 'namespace':
            if namespace is not None: raise ValueError('Nested namespace is not allowed')
            result.extend(leaves(item.get('tools', []), item.get('name')))
        elif kind == 'function':
            result.append({'name': item.get('name'), 'namespace': namespace, 'schema': item})
        else:
            raise ValueError('Unexpected advertised tool kind: ' + str(kind))
    return result


def inspect_tools(request):
    found = leaves(request.get('tools', []))
    native = {}
    extra = []
    for row in found:
        name, namespace = row['name'], row['namespace']
        if namespace is None and name in EXTRAS:
            extra.append(name)
            continue
        for leaf in ('python', 'finish'):
            if (namespace == 'mcp__pyrualean' and name == leaf) or \
               (namespace is None and name == 'mcp__pyrualean__' + leaf):
                if leaf in native: raise ValueError('Duplicate native tool')
                native[leaf] = {'name': name, **({'namespace': namespace} if namespace else {})}
                break
        else:
            raise ValueError('Unexpected exposed tool: ' + str((namespace, name)))
    if set(native) != {'python', 'finish'}:
        raise ValueError('Actual native Python/finish tools missing')
    if len(extra) != len(set(extra)):
        raise ValueError('Duplicate builtin auxiliary tools')
    return {'native': native, 'auxiliary_exposed': sorted(extra), 'all': found}


def sse(response):
    events = [{'type': 'response.created', 'response': {**response, 'status': 'in_progress', 'output': [], 'usage': None}}]
    for index, item in enumerate(response['output']):
        events.append({'type': 'response.output_item.added', 'output_index': index,
            'item': {**item, 'status': 'in_progress', **({'arguments': ''} if item['type'] == 'function_call' else {'content': []})}})
        if item['type'] == 'function_call':
            events += [
                {'type': 'response.function_call_arguments.delta', 'item_id': item['id'], 'output_index': index, 'delta': item['arguments']},
                {'type': 'response.function_call_arguments.done', 'item_id': item['id'], 'output_index': index, 'arguments': item['arguments']}]
        else:
            part = item['content'][0]
            events += [
                {'type': 'response.content_part.added', 'item_id': item['id'], 'output_index': index, 'content_index': 0,
                    'part': {'type': 'output_text', 'text': '', 'annotations': []}},
                {'type': 'response.output_text.delta', 'item_id': item['id'], 'output_index': index, 'content_index': 0, 'delta': part['text']},
                {'type': 'response.output_text.done', 'item_id': item['id'], 'output_index': index, 'content_index': 0, 'text': part['text']},
                {'type': 'response.content_part.done', 'item_id': item['id'], 'output_index': index, 'content_index': 0, 'part': part}]
        events.append({'type': 'response.output_item.done', 'output_index': index, 'item': item})
    events.append({'type': 'response.completed', 'response': response})
    return b''.join(b'event: ' + event['type'].encode() + b'\ndata: ' + encoded({**event, 'sequence_number': i}) + b'\n\n'
                    for i, event in enumerate(events))


def response_for(request, number, case, tools):
    invalid = case in {'wrong_model', 'missing_usage', 'invalid_usage'}
    if invalid:
        action, args = 'text', None
    elif number == 1:
        action, args = 'python', {'code': 'time.sleep(600)' if case == 'hung_cell' else CODE_ONE}
    elif number == 2:
        action, args = 'python', {'code': CODE_TWO}
    elif number == 3 and case == 'extra_cell':
        action, args = 'python', {'code': "print('EXTRA_CELL_MUST_NOT_EXECUTE')"}
    elif number == (4 if case == 'extra_cell' else 3):
        action, args = 'finish', {'status': 'stuck', 'summary': 'synthetic native smoke'}
    else:
        action, args = 'text', None
    if action == 'text':
        output = [{'id': f'msg_{number}', 'type': 'message', 'role': 'assistant', 'status': 'completed',
            'phase': 'final_answer', 'content': [{'type': 'output_text', 'text': 'NATIVE_FAKE_DONE', 'annotations': []}]}]
    else:
        output = [{'id': f'fc_{number}', 'type': 'function_call', 'call_id': f'call_{number}',
                   'status': 'completed', **tools['native'][action], 'arguments': json.dumps(args)}]
    usage = {'input_tokens': 20, 'output_tokens': 5, 'total_tokens': 25,
        'input_tokens_details': {'cached_tokens': 0}, 'output_tokens_details': {'reasoning_tokens': 1}}
    if case == 'missing_usage': usage = None
    if case == 'invalid_usage': usage = {**usage, 'input_tokens': True}
    return {'id': f'resp_native_fake_{number}', 'object': 'response', 'created_at': 1,
        'model': 'WRONG_SYNTHETIC_MODEL' if case == 'wrong_model' else MODEL,
        'status': 'completed', 'output': output, 'usage': usage}


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args): pass

    def reply(self, status, raw, content_type='application/json'):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(raw)
        self.wfile.flush()
        self.close_connection = True

    def do_GET(self):
        self.server.state['unexpected_paths'].append({'method': 'GET', 'path': self.path})
        self.reply(404, b'{}')

    def do_POST(self):
        state = self.server.state
        with self.server.lock:
            number = len(state['requests']) + 1
            record = {'number': number, 'path': self.path, 'time_unix': time.time()}
            state['requests'].append(record)
        folder = self.server.root / f'http-{number:02d}'
        folder.mkdir(exist_ok=False)
        try:
            size = int(self.headers.get('Content-Length', '-1'))
            if self.path != '/v1/responses' or size < 0 or size > 4 * 1024**2:
                raise ValueError('Unexpected route or body size')
            if number > 6: raise ValueError('Fixed HTTP attempt limit exceeded')
            if self.headers.get('Authorization') != 'Bearer FAKE_ONLY_NOT_A_REAL_CREDENTIAL':
                raise ValueError('Fixture credential mismatch')
            if self.headers.get('Content-Encoding', 'identity') != 'identity':
                raise ValueError('Compressed fixture request')
            raw = self.rfile.read(size)
            save(folder / 'request.bin', raw)
            request = json.loads(raw)
            record['request_sha256'] = hashlib.sha256(raw).hexdigest()
            record['requested_model'] = request.get('model')
            record['reasoning'] = request.get('reasoning')
            if request.get('model') != MODEL or request.get('reasoning', {}).get('effort') != 'high':
                raise ValueError('Wrong request model or reasoning')
            tools = inspect_tools(request)
            save(folder / 'tool-schema.json', encoded(tools))
            record['tools'] = tools
            case = self.server.case
            status, content_type = 200, 'text/event-stream'
            if case == 'rate_limit':
                status, content_type = 429, 'application/json'
                reply = encoded({'error': {'type': 'rate_limit_error', 'message': 'Synthetic 429; never a real provider.'}})
            elif case == 'bad_sse':
                reply = b'event: response.completed\ndata: {bad json\n\n'
            else:
                response = response_for(request, number, case, tools)
                save(folder / 'response-envelope.json', encoded(response))
                reply = sse(response)
                if case == 'incomplete_sse':
                    reply = reply[:reply.index(b'event: response.completed')]
            save(folder / 'response.bin', reply)
            record.update(http_status=status, response_sha256=hashlib.sha256(reply).hexdigest(), response_bytes=len(reply))
            save(folder / 'record.json', encoded(record))
            self.reply(status, reply, content_type)
        except Exception as exc:
            record['fixture_error'] = type(exc).__name__ + ': ' + str(exc)
            save(folder / 'error.json', encoded(record))
            self.reply(400, encoded({'error': {'message': 'Local fixture rejected request'}}))


def start(root, case):
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    server.daemon_threads = True
    server.root, server.case = root, case
    server.state = {'requests': [], 'unexpected_paths': []}
    server.lock = threading.Lock()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread
