"""Separate supported learned decisions from baseline retention in the preflight."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal
from repro.recovery_context.learning import predict


def analyze(out, audit_path):
    proof, terminal = read(audit_path), read(out/'results.json')
    manifest = verify_seal(read(out/'manifest.json'))
    if (proof['schema'] != 'recovery-context-preflight-audit-v1' or not proof['complete_valid']
            or proof['terminal_sha256'] != sha(out/'results.json')
            or proof['manifest_sha256'] != manifest['sha256']
            or terminal['rows_sha256'] != sha(out/'rows.json')):
        raise ValueError('completed valid preflight audit required')
    for rel, expected in manifest['inputs'].items():
        if sha(out/rel) != expected:
            raise ValueError('preflight frozen input drift')
    rows = read(out/'rows.json')
    models = {mode: read(out/'models'/f'{mode}.json') for mode in manifest['arms'] if mode != 'simple'}
    by_event = {(e['arm'], e['case'], e['checkpoint']): e for e in proof['events']}
    if len(by_event) != len(proof['events']):
        raise ValueError('duplicate audited event')
    summary = {}
    for arm, group in rows.items():
        stats = {'successes': 0, 'episodes': len(group), 'physical_steps': 0, 'state_queries': 0,
                 'same_action_trajectories_as_simple': 0, 'gains': [], 'regressions': [],
                 'checked_events': 0, 'supported_events': 0, 'unsupported_events': 0,
                 'baseline_retention_outside_support': 0, 'suppressed_baseline': 0,
                 'new_activations': 0, 'positive_step_repairs': 0}
        for cid, row in group.items():
            directory = (out/row['result_path']).parent
            if not row['valid'] or sha(directory/'result.json') != row['receipt']['result_sha256']:
                raise ValueError('preflight native result drift')
            result = read(directory/'result.json')
            if result != row['result']:
                raise ValueError('stored preflight result differs')
            for name in ('native_runtime/messages.json', 'actions.json'):
                if sha(directory/name) != result['evidence_sha256'][name]:
                    raise ValueError('preflight raw evidence drift')
            stats['successes'] += bool(result['success'])
            stats['physical_steps'] += result['env_steps']
            stats['state_queries'] += result['public_state_queries']
            simple = rows['simple'][cid]
            base_dir = (out/simple['result_path']).parent
            if sha(base_dir/'actions.json') != simple['result']['evidence_sha256']['actions.json']:
                raise ValueError('simple trajectory drift')
            stats['same_action_trajectories_as_simple'] += sha(directory/'actions.json') == sha(base_dir/'actions.json')
            if result['success'] and not simple['result']['success']:
                stats['gains'].append(cid)
            if simple['result']['success'] and not result['success']:
                stats['regressions'].append(cid)
            point, log = None, None
            for message in read(directory/'native_runtime/messages.json'):
                if message.get('role') != 'tool':
                    continue
                for line in json.loads(message['content']).get('stdout', '').splitlines():
                    if line.startswith('EVOLUTION_CHECKPOINT '):
                        point = json.loads(line.split(' ', 1)[1])
                    elif line.startswith('RECOVERY_CONTEXT '):
                        if log is not None:
                            raise ValueError('duplicate context log')
                        log = json.loads(line.split(' ', 1)[1])
                    elif line.startswith('EVOLUTION_INTERVENTION '):
                        event = json.loads(line.split(' ', 1)[1])
                        audited = by_event[(arm, cid, point['index'])]
                        if not audited['matches'] or event['fired'] != audited['fired'] or event['steps'] != audited['repair_steps']:
                            raise ValueError('preflight intervention differs from audit')
                        stats['checked_events'] += 1
                        stats['positive_step_repairs'] += event['steps'] > 0
                        if arm != 'simple':
                            if log is None:
                                raise ValueError('missing context log')
                            p = predict(models[arm], log['values'], baseline_active=log['baseline_active'])
                            if p['intervene'] != event['fired'] or log['decision'] != event['fired']:
                                raise ValueError('predictor differs from native decision')
                            stats['supported_events'] += p['supported']
                            stats['unsupported_events'] += not p['supported']
                            stats['baseline_retention_outside_support'] += not p['supported'] and log['baseline_active']
                            stats['suppressed_baseline'] += log['baseline_active'] and not p['intervene']
                            stats['new_activations'] += not log['baseline_active'] and p['intervene']
                        log = None
        if stats['checked_events'] != sum(e['arm'] == arm for e in proof['events']):
            raise ValueError('audited event coverage differs')
        summary[arm] = stats
    return {'schema': 'recovery-context-preflight-mechanism-v1', 'audit_sha256': sha(audit_path),
            'manifest_sha256': manifest['sha256'], 'terminal_sha256': sha(out/'results.json'),
            'analyzer_sha256': sha(__file__), 'arms': summary, 'new_native_attempts': 0, 'new_model_calls': 0,
            'scope': 'Mechanism/cost analysis of the 24 exposed preflight attempts. Baseline retention '
                     'is separated from supported learned decisions; no new rollout or generalization claim.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve())
    if args.out.exists():
        if read(args.out) != result:
            raise ValueError('stored mechanism analysis differs')
    else:
        write_new(args.out, result)
    print(json.dumps(result['arms']))


if __name__ == '__main__':
    main()
