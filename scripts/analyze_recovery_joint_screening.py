"""Explain the audited joint pilot's library use and regressions without rollouts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, digest, verify_seal
from repro.recovery_joint.anchored import build_support, prediction, choose
from repro.recovery_joint.applicability import predict
from scripts.check_recovery_anchored_runtime import public_context
from scripts.report_recovery_ablation import paired


def events(directory):
    result, point = [], None
    for msg in read(directory/'native_runtime/messages.json'):
        if msg.get('role') != 'tool':
            continue
        for line in json.loads(msg['content']).get('stdout', '').splitlines():
            if line.startswith('EVOLUTION_CHECKPOINT '):
                point = json.loads(line.split(' ', 1)[1])
            elif line.startswith('EVOLUTION_INTERVENTION '):
                if point is None:
                    raise ValueError('event without checkpoint')
                result.append((point, json.loads(line.split(' ', 1)[1])))
                point = None
    return result


def analyze(out, audit_path):
    proof, terminal = read(audit_path), read(out/'results.json')
    if not proof.get('audit_valid') or not proof.get('complete_valid') or proof['terminal_sha256'] != sha(out/'results.json'):
        raise ValueError('matching complete pilot audit required')
    manifest = verify_seal(read(out/'manifest.json'))
    if (proof['manifest_sha256'] != manifest['sha256'] or terminal['manifest_sha256'] != manifest['sha256']
            or sha(out/'objects.json') != manifest['inputs']['objects.json']):
        raise ValueError('base or manifest binding differs')
    plan = verify_seal(read(out/'screening-plan.json'))
    if sha(out/'screening-plan.json') != terminal['screening_plan_sha256']:
        raise ValueError('screening plan changed')
    matrices = {}
    for arm in ('actions_simple', 'fixed_library_learned', 'joint_learned'):
        path = out/'matrices/screening'/f'{arm}.json'
        if sha(path) != terminal['screening_matrices'][arm]:
            raise ValueError('screening matrix changed')
        matrices[arm] = read(path)
        for row in matrices[arm].values():
            d = (out/row['result_path']).parent
            if (read(d/'result.json') != row['result'] or read(d/'receipt.json') != row['receipt']
                    or sha(d/'result.json') != row['receipt']['result_sha256']):
                raise ValueError('episode evidence binding differs')
            for filename in ('actions.json', 'native_runtime/messages.json', 'final_state.json'):
                if sha(d/filename) != row['result']['evidence_sha256'][filename]:
                    raise ValueError('native trajectory differs')
    fixed, joint, simple = (matrices[a] for a in ('fixed_library_learned', 'joint_learned', 'actions_simple'))
    comparisons = {'fixed_to_joint': paired(fixed, joint), 'simple_to_joint': paired(simple, joint)}
    identical_actions = identical_final = 0
    for cid, row in joint.items():
        a, b = (out/fixed[cid]['result_path']).parent, (out/row['result_path']).parent
        identical_actions += sha(a/'actions.json') == sha(b/'actions.json')
        identical_final += sha(a/'final_state.json') == sha(b/'final_state.json')
    audited_events = proof['learned_trigger_events']['screening/joint_learned']['events']
    selections = Counter(e['selected_body'] or 'continue' for e in audited_events)
    positive_steps = Counter(e['selected_body'] for e in audited_events if e['steps'] > 0)
    entries = []
    for e in plan['plans']['joint_learned']['entries']:
        record_path = out/'learning'/e['id']/'record.json'
        if sha(record_path) != terminal['record_sha256'][e['id']]:
            raise ValueError('training record changed')
        record = read(record_path)
        if record['model'] != e['model']:
            raise ValueError('deployed model differs from training record')
        entries.append({**e, 'support': build_support(e['model'], read(out/'learning'/e['id']/'samples.json'))})
    base = next(e for e in entries if e['id'] == 'fixed_simple')
    monitor = read(out/'objects.json')['base']['pair']['monitor_expression']
    regressions = []
    for cid, row in joint.items():
        if not simple[cid]['result']['success'] or row['result']['success']:
            continue
        sd, jd = (out/simple[cid]['result_path']).parent, (out/row['result_path']).parent
        sa, ja = read(sd/'actions.json'), read(jd/'actions.json')
        joint_events = {p['index']: (p, e) for p, e in events(jd)}
        divergence = None
        for sp, se in events(sd):
            if sp['index'] not in joint_events:
                continue
            jp, je = joint_events[sp['index']]
            step = sp['step']
            if (step == jp['step'] and sa[:step] == ja[:step]
                    and se['steps'] > 0 and je['steps'] == 0):
                x = jp['features']
                active = bool(eval(monitor, {'__builtins__': {'bool': bool}}, public_context(x)))
                divergence = {'checkpoint': jp['index'], 'common_physical_prefix_sha256': digest(sa[:step]),
                    'simple_repair_steps': se['steps'], 'old_joint_fired': je['fired'],
                    'reached': bool(x[0]), 'closed_jaw': bool(x[3]), 'cached_holding': bool(x[4]),
                    'arms': int(x[7]*2), 'old_simple_body_prediction': predict(base['model'], x),
                    'context_supported_prediction': prediction(base['model'], base['support'], x),
                    'anchored_offline_choice': choose(entries, x, baseline_id='fixed_simple', baseline_active=active),
                    'scope': 'Post-hoc decision on an observed common prefix, not a new complete episode.'}
                break
        regressions.append({'case': cid, 'first_missed_repair_at_common_prefix': divergence})
    return {'schema': 'joint-screening-mechanism-analysis-v1', 'audit_sha256': sha(audit_path),
            'terminal_sha256': sha(out/'results.json'), 'comparisons': comparisons,
            'fixed_joint_identical_action_trajectories': identical_actions,
            'fixed_joint_identical_final_states': identical_final, 'screening_cases': len(joint),
            'inferred_selected_body_counts': dict(selections),
            'inferred_positive_step_body_counts': dict(positive_steps), 'regressions_against_simple': regressions,
            'new_native_attempts': 0, 'new_model_requests': 0,
            'scope': 'Post-hoc explanation of the audited initial pilot. Body selection is inferred from '
                     'the audited compiled dispatcher and predictor. Anchored choices are offline diagnostics '
                     'on exposed screening states, not fresh transfer evidence or measured corrected success.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve())
    if args.out.exists():
        if read(args.out) != result:
            raise ValueError('stored analysis differs')
    else:
        write_new(args.out, result)
    print(json.dumps({k: result[k] for k in ('comparisons', 'fixed_joint_identical_action_trajectories',
        'inferred_positive_step_body_counts', 'new_native_attempts', 'new_model_requests')}))


if __name__ == '__main__':
    main()
