"""Read-only phase decomposition of the completed fixed-budget development screen."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'results/native-budget-screen-v1-20261116/audit.json'
RUN = ROOT / 'runs/native-budget-screen-v1-20261116'
KEYS = ('input_tokens', 'cached_input_tokens', 'uncached_input_tokens',
        'output_tokens', 'reasoning_output_tokens', 'total_tokens')


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def summarize(calls):
    return {'calls': len(calls), 'request_wait_s': sum(c['request_wait_s'] for c in calls),
            'python_cells': sum(c['python_cells'] for c in calls),
            'generated_code_utf8_bytes': sum(c['generated_code_utf8_bytes'] for c in calls),
            'tokens': {k: {'known_sum': sum(c['tokens'][k] for c in calls if c['tokens'][k] is not None),
                           'unknown_records': sum(c['tokens'][k] is None for c in calls)}
                       for k in (*KEYS, 'output_minus_reported_reasoning_tokens')}}


def profile():
    audit = read(AUDIT)
    require(audit['complete'] and audit['new_episodes'] == len(audit['rows']) == 60,
            'requires the complete development screen')
    calls, episodes = [], []
    for row in audit['rows']:
        case = row['case']
        folder = RUN / case['id'] / 'episode'
        require(sha(folder / 'result.json') == row['result_sha256'], 'changed result')
        result = read(folder / 'result.json')
        require(result['case'] == case, 'case changed')
        for name, checksum in result['evidence_sha256'].items():
            path = (folder / name).resolve()
            require(path.is_relative_to(folder.resolve()) and sha(path) == checksum, 'changed sealed file')
        records = result['accounting']['model_records']
        require(len(records) == row['model_calls'] == result['model_calls'], 'call count differs')
        turns, cursor = read(folder / 'tool_turns.json'), 0
        case_calls = []
        for index, record in enumerate(records, 1):
            call = folder / 'arbitration' / f'model_{index:02d}'
            require(read(call / 'record.json') == record and record['attempt'] == index, 'call identity differs')
            require(sha(call / 'request.body') == record['request_sha256']
                    and sha(call / 'response.body') == record['response_sha256'], 'wire identity differs')
            request, response = read(call / 'request.body'), read(call / 'response.body')
            require(record['status'] == 'valid_reply', 'unexpected provider fault')
            effort = 'low' if case['method'] == 'native_low' else 'high'
            require(request['reasoning_effort'] == effort, 'effort differs')
            raw = response['usage']
            tokens = {'input_tokens': raw['prompt_tokens'], 'output_tokens': raw['completion_tokens'],
                      'total_tokens': raw['total_tokens'],
                      'cached_input_tokens': (raw.get('prompt_tokens_details') or {}).get('cached_tokens'),
                      'reasoning_output_tokens': (raw.get('completion_tokens_details') or {}).get('reasoning_tokens')}
            require(tokens == record['tokens'], 'raw usage differs')
            tokens['uncached_input_tokens'] = (tokens['input_tokens'] - tokens['cached_input_tokens']
                                               if tokens['cached_input_tokens'] is not None else None)
            tokens['output_minus_reported_reasoning_tokens'] = (
                tokens['output_tokens'] - tokens['reasoning_output_tokens']
                if tokens['reasoning_output_tokens'] is not None else None)
            tool_calls = response['choices'][0]['message'].get('tool_calls', [])
            names = [c['function']['name'] for c in tool_calls]
            code_bytes, python_cells, env_steps = 0, 0, 0
            for tool_call in tool_calls:
                function = tool_call['function']
                require(cursor < len(turns) and turns[cursor]['tool'] == function['name'], 'tool alignment differs')
                env_steps += turns[cursor]['env_steps'] or 0
                cursor += 1
                if function['name'] == 'python':
                    code_bytes += len(json.loads(function['arguments'])['code'].encode('utf-8'))
                    python_cells += 1
            # This label uses the actual response; it is not available before the call.
            phase = 'finish' if names == ['finish'] else 'initial' if index == 1 else 'continuation'
            case_calls.append({'case': case['id'], 'task': case['task'], 'seed': case['seed'],
                               'method': case['method'], 'attempt': index, 'phase': phase,
                               'phase_available_before_call': False, 'tokens': tokens,
                               'request_wait_s': record['wall_s'], 'python_cells': python_cells,
                               'generated_code_utf8_bytes': code_bytes, 'executed_env_steps': env_steps,
                               'request_sha256': record['request_sha256'], 'response_sha256': record['response_sha256']})
        require(cursor == len(turns), 'unmatched tool turn')
        total = summarize(case_calls)
        require(all(total['tokens'][k] == row['tokens'][k] for k in KEYS), 'audited usage differs')
        ledger = [json.loads(line) for line in (folder / 'calls.jsonl').read_text(encoding='utf-8').splitlines() if line]
        episodes.append({'case': case, 'result_sha256': row['result_sha256'],
                         'sealed_files': len(result['evidence_sha256']), 'env_steps': result['env_steps'],
                         'action_count': result['action_count'], 'primitive_count': result['primitive_count'],
                         'primitive_calls_by_name': dict(Counter(r['tool'] for r in ledger)),
                         'tool_errors': sum(not t['ok'] for t in turns)})
        calls.extend(case_calls)
    arms = {}
    for method in ('native_high', 'native_low'):
        rs = [c for c in calls if c['method'] == method]
        es = [e for e in episodes if e['case']['method'] == method]
        total = summarize(rs)
        require(all(total['tokens'][k] == audit['arms'][method]['tokens'][k] for k in KEYS), 'arm usage differs')
        arms[method] = {'total': total,
                        'phases': {phase: summarize([c for c in rs if c['phase'] == phase])
                                   for phase in ('initial', 'continuation', 'finish')},
                        'execution': {k: sum(e[k] for e in es)
                                      for k in ('env_steps', 'action_count', 'primitive_count', 'tool_errors')}}
    return {'schema': 'native-budget-screen-phase-profile-v1', 'source_audit_sha256': sha(AUDIT),
            'analyzer_sha256': sha(Path(__file__)), 'new_model_calls': 0, 'new_rollouts': 0,
            'confirmation_data_used': False, 'causal_mechanism_identified': False,
            'episodes': episodes, 'calls': calls, 'arms': arms}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = profile()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'episodes': len(result['episodes']), 'calls': len(result['calls']),
                      'sealed_files': sum(e['sealed_files'] for e in result['episodes']),
                      'arms': result['arms']}, ensure_ascii=False))
