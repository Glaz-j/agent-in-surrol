"""Export sealed public feedback for discordant confirmation outcomes, without replay."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'results/native-budget-confirmation-v1-20261116/audit.json'
RUN = ROOT / 'runs/native-budget-confirmation-v1-20261116'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def extract():
    audit = read(AUDIT)
    require(audit['schema'] == 'native-fixed-budget-confirmation-audit-v1'
            and audit['complete'] and audit['new_episodes'] == 200, 'complete confirmation audit required')
    pairs = [p for p in audit['comparisons']['native_low']['pairs']
             if p['native_success'] != p['candidate_success']
             or p['native_protocol_complete'] != p['candidate_protocol_complete']]
    scenes = []
    for pair in pairs:
        arms = {}
        for method in ('native_high', 'native_low'):
            row = next(r for r in audit['rows'] if r['case']['task'] == pair['task']
                       and r['case']['seed'] == pair['seed'] and r['case']['method'] == method)
            folder = RUN / row['case']['id'] / 'episode'
            require(sha(folder / 'result.json') == row['result_sha256'], 'changed result')
            result = read(folder / 'result.json')
            require(result['case'] == row['case'], 'changed case')
            for name, checksum in result['evidence_sha256'].items():
                path = (folder / name).resolve()
                require(path.is_relative_to(folder.resolve()) and sha(path) == checksum, 'changed sealed evidence')
            calls = []
            for record in result['accounting']['model_records']:
                call = folder / 'arbitration' / f"model_{record['attempt']:02d}"
                require(read(call / 'record.json') == record, 'call receipt differs')
                require(sha(call / 'request.body') == record['request_sha256']
                        and sha(call / 'response.body') == record['response_sha256'], 'wire identity differs')
                request, response = read(call / 'request.body'), read(call / 'response.body')
                latest_feedback = []
                for message in reversed(request['messages']):
                    if message['role'] != 'tool':
                        break
                    latest_feedback.append(message['content'])
                tools = response['choices'][0]['message'].get('tool_calls', [])
                calls.append({'attempt': record['attempt'], 'request_sha256': record['request_sha256'],
                              'response_sha256': record['response_sha256'],
                              'preceding_public_tool_feedback': list(reversed(latest_feedback)),
                              'generated_tools': [{'name': t['function']['name'],
                                                   'arguments': json.loads(t['function']['arguments'])} for t in tools]})
            arms[method] = {'case': row['case'], 'result_sha256': row['result_sha256'],
                            'status': result['status'], 'environment_success': result['success'],
                            'model_calls': result['model_calls'], 'env_steps': result['env_steps'],
                            'finish': result['finish'], 'final_state': read(folder / 'final_state.json'),
                            'final_state_sha256': sha(folder / 'final_state.json'), 'calls': calls}
        scenes.append({'pair': pair, 'arms': arms})
    return {'schema': 'budget-confirmation-discordances-v1', 'source_audit_sha256': sha(AUDIT),
            'extractor_sha256': sha(Path(__file__)), 'posthoc_description': True,
            'causal_claim': False, 'new_model_calls': 0, 'new_rollouts': 0, 'scenes': scenes}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = extract()
    with args.out.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'discordant_scenes': len(result['scenes']), 'new_model_calls': 0, 'new_rollouts': 0}))
