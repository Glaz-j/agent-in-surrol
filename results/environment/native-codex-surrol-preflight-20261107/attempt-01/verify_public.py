"""Verify this portable public archive using only Python's standard library.

This reads files only: no network, Codex, simulator, process control or credentials.
It does NOT rerun the 773-check private audit, inspect live processes, or prove
private bridge byte equality. Original private summaries are identified as such.
"""
from pathlib import Path
import ast
import hashlib
import json


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def strict(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise ValueError('duplicate JSON key')
            value[key] = item
        return value
    def nonfinite(_):
        raise ValueError('non-finite JSON number')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def sse(raw):
    result = []
    ended = False
    for block in raw.decode('utf-8').replace('\r\n', '\n').split('\n\n'):
        kind, data = None, []
        for line in block.splitlines():
            if not line or line.startswith(':'):
                continue
            key, sep, value = line.partition(':')
            if not sep:
                raise ValueError('malformed SSE line')
            value = value[1:] if value.startswith(' ') else value
            if key == 'event':
                if kind is not None:
                    raise ValueError('duplicate SSE event')
                kind = value
            elif key == 'data':
                data.append(value)
            elif key not in ('id', 'retry'):
                raise ValueError('unsupported SSE field')
        if not data:
            continue
        text = '\n'.join(data)
        if text == '[DONE]':
            if ended:
                raise ValueError('duplicate DONE')
            ended = True
            continue
        if ended:
            raise ValueError('data after DONE')
        event = strict(text)
        if kind not in (None, event['type']):
            raise ValueError('SSE event/type mismatch')
        result.append(event)
    return result


def tool_leaves(items, namespace=None):
    result = []
    for item in items:
        if item.get('type') == 'namespace' and namespace is None:
            result.extend(tool_leaves(item['tools'], item['name']))
        elif item.get('type') == 'function':
            result.append((namespace, item['name']))
        else:
            raise ValueError('unsupported tool schema')
    return result


def state_repr(text):
    # Parse recorded public dataclass output; never execute the policy or repr.
    node = ast.parse(text, mode='eval').body
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or node.func.id != 'State' or node.args:
        raise ValueError('unexpected recorded State form')
    if any(k.arg is None for k in node.keywords) or len({k.arg for k in node.keywords}) != len(node.keywords):
        raise ValueError('ambiguous recorded State fields')
    return {k.arg: ast.literal_eval(k.value) for k in node.keywords}


def main():
    root = Path(__file__).resolve().parent
    assertions = 0
    def check(ok, label):
        nonlocal assertions
        assertions += 1
        if not ok:
            raise ValueError(label)
    def read(relative):
        return strict((root / relative).read_bytes())
    def lines(relative):
        return [strict(x) for x in (root / relative).read_bytes().splitlines() if x]

    index = read('index.json')
    indexed = index['files']
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p.name != 'index.json'}
    check(actual == set(indexed), 'unindexed or missing package files')
    for relative, entry in indexed.items():
        path = (root / relative).resolve()
        check(root in path.parents, 'index path escapes archive')
        raw = path.read_bytes()
        check(len(raw) == entry['bytes'] and sha(raw) == entry['sha256'], 'index mismatch: ' + relative)
    check(index['file_count'] == len(indexed), 'index count')
    check(index['indexed_bytes'] == sum(x['bytes'] for x in indexed.values()), 'index bytes')
    for relative, entry in read('provenance/copy-map.json')['files'].items():
        check(indexed[relative]['sha256'] == entry['sha256'] and indexed[relative]['bytes'] == entry['bytes'], 'copy provenance: ' + relative)

    report = read('report.json')
    provenance = read('provenance/packaging.json')
    check(sha((root / 'report.json').read_bytes()) == provenance['original_report_sha256'], 'original report bytes')
    check(sha((root / 'source/audit_private.py').read_bytes()) == provenance['original_private_audit_source_sha256'], 'private audit source bytes')
    check(report['passed'] is True and report['checks'] == 773 and report['failures'] == [], 'recorded private audit status')
    plan = read('evidence/run/plan.json')
    identity = plan['identity']
    check(sha(canonical(identity)) == plan['plan_sha256'] == report['plan_sha256'], 'plan identity')
    for name, digest in identity['implementation'].items():
        check(sha((root / 'source/launcher' / name).read_bytes()) == digest, 'launcher source: ' + name)
    check(sha((root / 'provenance/registered-contract.md').read_bytes()) == identity['protocol_document']['sha256'], 'registered contract')

    native = read('evidence/episode/result.json')
    ledger = lines('evidence/episode/calls.jsonl')
    events = lines('evidence/episode/codex_events.jsonl')
    turns = read('evidence/episode/tool_turns.json')
    started, completed = [], []
    for event in events:
        item = event.get('item') or {}
        if item:
            check(item['type'] in ('agent_message', 'reasoning', 'mcp_tool_call', 'todo_list'), 'non-native actual tool')
        if item.get('type') == 'mcp_tool_call':
            check(item.get('server') == 'pyrualean' and item.get('tool') in ('python', 'finish'), 'unexpected MCP tool')
            if event['type'] == 'item.started':
                started.append(item)
            elif event['type'] == 'item.completed':
                completed.append(item)
    check([x['id'] for x in started] == [x['id'] for x in completed], 'MCP start/completion identity')
    check([x['tool'] for x in completed] == ['python', 'finish'], 'actual MCP call sequence')
    check(all(x.get('status') == 'completed' and x.get('error') is None for x in completed), 'MCP errors')

    native_tools = {('mcp__pyrualean', 'python'), ('mcp__pyrualean', 'finish')}
    allowed = native_tools | {(None, x) for x in identity['approved_exposed_auxiliary_schemas']}
    folders = sorted((root / 'evidence/guard').glob('guard-*'))
    check(len(folders) == report['http_attempts'] == 3, 'HTTP attempt denominator')
    totals = dict(input_tokens=0, cached_input_tokens=0, output_tokens=0, reasoning_output_tokens=0, total_tokens=0)
    requests, wire_calls = [], []
    for number, folder in enumerate(folders, 1):
        raw_request = (folder / 'request.bin').read_bytes()
        raw_response = (folder / 'response.bin').read_bytes()
        request = strict(raw_request)
        record = strict((folder / 'record.json').read_bytes())
        requests.append(request)
        check(record['index'] == number and record['request_sha256'] == sha(raw_request), 'guard request hash')
        check(record['response_sha256'] == record['released_sha256'] == sha(raw_response), 'guard response hash')
        check(record['request_bytes'] == len(raw_request) and record['response_bytes'] == len(raw_response), 'guard byte counts')
        check(record['released'] is True and record['response_entity_complete'] is True and record['upstream_status'] == 200, 'guard terminal release')
        check(record['eof_received_unix'] <= record['release_started_unix'] <= record['finished_unix'], 'guard EOF/release order')
        check(request['model'] == 'gpt-6-astra' and request['reasoning']['effort'] == 'high' and request['stream'] is True, 'actual request model/reasoning')
        exposed = tool_leaves(request['tools'])
        check(len(exposed) == 6 and set(exposed) == allowed, 'advertised schema contract')
        stream = sse(raw_response)
        check(stream[0]['type'] == 'response.created' and stream[-1]['type'] == 'response.completed', 'complete SSE boundaries')
        check(sum(e['type'] == 'response.created' for e in stream) == sum(e['type'] == 'response.completed' for e in stream) == 1, 'unique response lifecycle')
        response = stream[-1]['response']
        check(response['model'] == 'gpt-6-astra' and response['status'] == 'completed', 'provider declared identity')
        seq = [e['sequence_number'] for e in stream if 'sequence_number' in e]
        check(bool(seq) and seq == list(range(seq[0], seq[0] + len(seq))), 'SSE sequence numbers')
        check(all(e.get('model') in (None, 'gpt-6-astra') and e.get('response_id', response['id']) == response['id'] and
                  ('response' not in e or (e['response']['id'] == response['id'] and e['response'].get('model') in (None, 'gpt-6-astra'))) for e in stream), 'SSE response identities')
        added = {e['output_index']: e['item'] for e in stream if e['type'] == 'response.output_item.added'}
        done = {e['output_index']: e['item'] for e in stream if e['type'] == 'response.output_item.done'}
        check(set(added) == set(done) == set(range(len(response['output']))), 'SSE output indices')
        for i, item in enumerate(response['output']):
            check(done[i] == item, 'final output equals done output')
            check(all(added[i].get(k) == item.get(k) for k in ('id', 'type', 'name', 'namespace', 'call_id', 'role')), 'output identity')
            check(item['type'] in ('message', 'function_call'), 'unexpected completed output')
            if item['type'] == 'function_call':
                check((item.get('namespace'), item['name']) in native_tools, 'forbidden actual wire call')
                delta = ''.join(e['delta'] for e in stream if e['type'] == 'response.function_call_arguments.delta' and e['output_index'] == i)
                arg_done = [e['arguments'] for e in stream if e['type'] == 'response.function_call_arguments.done' and e['output_index'] == i]
                check(delta == item['arguments'] and arg_done == [item['arguments']], 'complete argument assembly')
                wire_calls.append((item['name'], strict(item['arguments']), item['call_id'], number))
        usage = response['usage']
        check(all(type(usage.get(k)) is int and usage[k] >= 0 for k in ('input_tokens', 'output_tokens', 'total_tokens')), 'integer nonnegative usage')
        check(usage['total_tokens'] == usage['input_tokens'] + usage['output_tokens'], 'token total sum')
        cached = usage['input_tokens_details']['cached_tokens']
        reasoning = usage['output_tokens_details']['reasoning_tokens']
        check(type(cached) is int and 0 <= cached <= usage['input_tokens'], 'cached input subset')
        check(type(reasoning) is int and 0 <= reasoning <= usage['output_tokens'], 'reasoning output subset')
        for key in ('input_tokens', 'output_tokens', 'total_tokens'):
            totals[key] += usage[key]
        totals['cached_input_tokens'] += cached
        totals['reasoning_output_tokens'] += reasoning
        check(record['validation']['usage'] == usage and record['validation']['response_id'] == response['id'], 'guard summary matches SSE')
    check([(name, args) for name, args, _, _ in wire_calls] == [(x['tool'], x['arguments']) for x in completed], 'wire calls match actual native calls')
    for tool, _, call_id, number in wire_calls:
        check(number < len(requests), 'next request contains tool feedback')
        feedback = [x for x in requests[number]['input'] if x.get('type') == 'function_call_output' and x.get('call_id') == call_id]
        check(len(feedback) == 1, 'tool feedback call id')
        expected = [x['text'] for x in next(x for x in completed if x['tool'] == tool)['result']['content'] if x['type'] == 'text']
        check(all(text in [x.get('text') for x in feedback[0]['output']] for text in expected), 'verbatim native feedback')
    check(totals == report['usage'] and all(native['generation'][k] == v for k, v in totals.items()), 'provider/native/report usage reconciliation')
    check(totals == dict(input_tokens=49468, cached_input_tokens=32512, output_tokens=307, reasoning_output_tokens=0, total_tokens=49775), 'frozen attempt cost')
    check(native['generation']['turns'] == native['planner_attempts'] == 1 and len([e for e in events if e['type'] == 'turn.completed']) == 1, 'one native outer turn/planner')
    check(not native['generation']['errors'] and not native['generation']['sandbox_flags'], 'native diagnostics')

    cell = (root / 'evidence/episode/workspace/cell_001.py').read_text(encoding='utf-8')
    check(cell == completed[0]['arguments']['code'], 'saved cell equals actual tool payload')
    check(len(list((root / 'evidence/episode/workspace').glob('cell_*.py'))) == 1, 'one cell file')
    prompt = (root / 'evidence/episode/prompt.txt').read_bytes()
    check(sha(prompt) == native['prompt']['sha256'], 'native prompt hash')
    check(any(x.get('text') == prompt.decode('utf-8') for item in requests[0]['input'] for x in item.get('content', [])), 'native prompt sent verbatim')
    check([x['tool'] for x in ledger] == ['view_env_state', 'move_to', 'move_to', 'view_env_state'], 'primitive sequence')
    check(sum(x.get('env_steps') or 0 for x in ledger) == sum(x['env_steps'] for x in turns) == native['env_steps'] == native['env_steps_total'] == 9, 'native step accounting')
    check(native['calls'] == len(ledger) == 4 and native['stateful_calls'] == sum(x['stateful'] for x in ledger) == 2, 'state/move accounting')
    check(native['environment_success'] is True and native['status'] == 'completed', 'backend recorded verdict')
    stdout = strict(completed[0]['result']['content'][0]['text'])['stdout']
    initial_line = next(x for x in stdout.splitlines() if ' State(step=0,' in x)
    final_line = next(x for x in stdout.splitlines() if x.startswith('Final: State('))
    initial_state = state_repr(initial_line[initial_line.index('State('):])
    final_state = state_repr(final_line[len('Final: '):])
    check(initial_state['step'] == 0 and initial_state['steps_left'] == 50 and initial_state['success'] is False, 'public initial state')
    check(final_state['step'] == 9 and final_state['success'] is True and final_state['terminated'] is True and final_state['truncated'] is False, 'public final state')
    check(final_state['desired_goal'] == initial_state['desired_goal'], 'goal unchanged')
    card = read('evidence/episode/card.json')
    check(card['task'] == native['task'] == 'NeedleReach' and card['seed'] == native['seed'] == 0 and card['max_env_steps'] == 50, 'registered development case')
    card_goal = ast.literal_eval(card['facts']['goal (desired_goal)'])
    check(all(abs(a - b) < 0.0001 for a, b in zip(card_goal, initial_state['desired_goal'])), 'card/public initial goal')
    check(ledger[2]['summary']['reached'] is False and ledger[2]['summary']['terminated'] is True and ledger[2]['summary']['final_dist'] / final_state['world_scale'] < 0.005, 'native success despite stricter move reach flag')

    binding = read('evidence/run/config-binding.json')
    startup = (root / 'derived/config.startup.derived.toml').read_bytes()
    expected = identity['config_template'].replace('${GUARD_PORT}', str(binding['guard_port'])).encode()
    final = (root / 'evidence/configuration/config.final.toml').read_bytes()
    append = ('\n[projects."' + identity['run_root'] + '/episode/workspace"]\ntrust_level = "trusted"\n').encode()
    check(startup == expected and sha(startup) == binding['actual_sha256'] == report['configuration']['startup_sha256'], 'derived startup config binding')
    check(final == startup + append and sha(final) == report['configuration']['final_sha256'], 'only workspace trust appended')
    cleanup = read('evidence/run/linux-cleanup.json')
    owner = read('evidence/windows-owner/owner-result.json')
    check(cleanup['linux_complete'] is True and cleanup['unit']['properties']['MainPID'] == '0' and not cleanup['observed_pids_alive'] and not cleanup['cgroup']['cgroup.procs'], 'recorded Linux cleanup')
    check(len(cleanup['ports']) == 3 and all(x['closed'] for x in cleanup['ports']), 'recorded listener closure')
    check(owner['windows_cleanup_complete'] is True and owner['supervisor_exit_code'] == 0 and not owner['errors'] and not owner['remaining_owned_workers'] and not owner['windows_fallback_actions'], 'recorded Windows cleanup')
    check(read('evidence/independent-audit/windows-current.json')['owner_result_sha256'] == sha((root / 'evidence/windows-owner/owner-result.json').read_bytes()), 'later Windows observation binding')
    check(read('evidence/run/observer-error.json')['error_type'] == 'FileNotFoundError' and cleanup['stop']['exit_code'] == 5, 'diagnostics retained')
    print(json.dumps({'verified': True, 'scope': 'portable public evidence only; not the 773-check private audit',
                      'indexed_files': len(indexed), 'public_assertions': assertions, 'http_attempts': 3,
                      'native_outer_turns': 1, 'python_cells': 1, 'finish_calls': 1, 'environment_steps': 9,
                      'recorded_environment_success': True, 'provider_reported_usage': totals,
                      'private_bridge_bytes_rechecked': False, 'live_process_state_rechecked': False,
                      'new_api_requests': 0, 'new_simulator_steps': 0}))


if __name__ == '__main__':
    main()
