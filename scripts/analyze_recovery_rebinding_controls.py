"""Post-hoc paired contrasts for the completely audited fixed-control study.

No new episodes, candidate selection, significance claims or expansion gate.
The four-arm interaction is a descriptive outcome contrast on exposed cases.
"""
import argparse
import itertools
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new


def analyze(root, proof_path):
    proof = verify_seal(read(proof_path))
    manifest = verify_seal(read(root/'manifest.json'))
    if (not proof['audit_valid'] or not proof['complete_valid']
            or proof['manifest_sha256'] != manifest['sha256']
            or proof['terminal_sha256'] != sha(root/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/report_recovery_rebinding_controls.py')):
        raise ValueError('complete matching native audit required')
    arms = manifest['arms']
    cases = {c['id']: c for c in manifest['cases']}
    records = {(r['arm'], r['case']): r for r in proof['records']}
    if len(records) != len(proof['records']) or set(records) != set(itertools.product(arms, cases)):
        raise ValueError('unique complete paired coverage required')
    if not all(r['valid'] for r in records.values()):
        raise ValueError('invalid execution in analysis')
    terminal = read(root/'results.json')
    matrices = {}
    for arm in arms:
        path = root/'matrices'/f'{arm}.json'
        if terminal['matrices'][arm] != sha(path):
            raise ValueError('audited matrix differs')
        matrices[arm] = read(path)
    traces, actions, bindings = {}, {}, {}
    for key in records:
        arm, cid = key
        dest = root/arm/cid
        result = read(dest/'result.json')
        receipt = read(dest/'receipt.json')
        if (receipt['result_sha256'] != sha(dest/'result.json') or not receipt['valid']
                or matrices[arm][cid]['result'] != result or matrices[arm][cid]['receipt'] != receipt):
            raise ValueError('episode receipt differs')
        for name in ('actions.json', 'public_trace.json'):
            if result['evidence_sha256'][name] != sha(dest/name):
                raise ValueError('episode trace differs')
        traces[key] = [{'name': t['name'], 'arguments': t['arguments']}
                       for t in read(dest/'public_trace.json') if t['name'] != 'view_env_state']
        actions[key] = read(dest/'actions.json')
        bindings[arm+'/'+cid] = sha(dest/'result.json')

    def first_difference(a, b):
        for index in range(max(len(a), len(b))):
            left = a[index] if index < len(a) else None
            right = b[index] if index < len(b) else None
            if left != right:
                return {'zero_based_index': index, 'left': left, 'right': right}
        return None

    contrasts = []
    trace_contrasts = []
    for condition in ('clean', 'shift'):
        ids = sorted(cid for cid, c in cases.items() if c['condition_group'] == condition)
        for left, right in itertools.combinations(arms, 2):
            a, b = ({cid: records[arm, cid] for cid in ids} for arm in (left, right))
            contrasts.append({'condition': condition, 'left': left, 'right': right,
                'cases': len(ids),
                'gains': [cid for cid in ids if not a[cid]['success'] and b[cid]['success']],
                'regressions': [cid for cid in ids if a[cid]['success'] and not b[cid]['success']],
                'step_delta_right_minus_left': sum(b[cid]['env_steps']-a[cid]['env_steps'] for cid in ids),
                'query_delta_right_minus_left': sum(b[cid]['public_state_queries']-a[cid]['public_state_queries'] for cid in ids)})
            for cid in ids:
                trace_contrasts.append({'case': cid, 'condition': condition, 'left': left, 'right': right,
                    'physical_actions_equal': actions[left, cid] == actions[right, cid],
                    'pre_injection_prefix_equal': actions[left, cid][:cases[cid]['parameters']['trigger_step']]
                        == actions[right, cid][:cases[cid]['parameters']['trigger_step']],
                    'first_physical_action_difference': first_difference(actions[left, cid], actions[right, cid]),
                    'first_nonobservation_call_difference': first_difference(traces[left, cid], traces[right, cid])})
    factorial = []
    for cid, case in cases.items():
        outcomes = {arm: records[arm, cid]['success'] for arm in arms}
        b, e, r, both = (int(outcomes[arm]) for arm in
                        ('instrumented', 'simple', 'refresh_open', 'refresh_open_simple'))
        factorial.append({'case': cid, 'condition': case['condition_group'],
            'program': case['program'], 'seed': case['seed'], 'outcomes': outcomes,
            'all_four_share_pre_injection_prefix': all(
                actions[arm, cid][:case['parameters']['trigger_step']]
                == actions['instrumented', cid][:case['parameters']['trigger_step']]
                for arm in ('simple', 'refresh_open', 'refresh_open_simple')),
            'combination_only_success': bool(both and not (b or e or r)),
            'combination_loses_single_arm_success': bool(not both and (e or r)),
            'additive_success_interaction': both-e-r+b})
    disturbance = []
    for arm in arms:
        for clean in (c for c in cases.values() if c['condition_group'] == 'clean'):
            matches = [c for c in cases.values() if c['condition_group'] == 'shift'
                       and c['program'] == clean['program'] and c['seed'] == clean['seed']]
            if len(matches) != 1:
                raise ValueError('one shifted counterpart per clean case required')
            shifted = matches[0]
            a, b = (records[arm, c['id']] for c in (clean, shifted))
            disturbance.append({'arm': arm, 'program': clean['program'], 'seed': clean['seed'],
                'clean_case': clean['id'], 'shift_case': shifted['id'],
                'clean_success': a['success'], 'shift_success': b['success'],
                'shift_injection_verified': b['injection']['verified'],
                'loss_under_shift': bool(a['success'] and not b['success'])})
    return seal({'schema': 'recovery-rebinding-paired-analysis-v1',
        'source_audit': {'path': proof_path.relative_to(ROOT).as_posix(), 'sha256': sha(proof_path)},
        'original_mechanism_gate_passed': proof['mechanism_comparison_valid'],
        'original_failed_prefix_comparisons': [c for c in proof['comparisons']
            if c['arm'] != 'historical' and not c['pre_injection_prefix_equal']],
        'analysis_disposition': 'Descriptive whole-controller outcomes only; does not override or reopen the original mechanism gate.',
        'analyzer_sha256': sha(__file__), 'paired_contrasts': contrasts,
        'episode_result_sha256': bindings, 'trace_contrasts': trace_contrasts,
        'factorial_cases': factorial, 'within_arm_disturbance_pairs': disturbance,
        'scope': 'Post-hoc descriptive analysis of six exposed program-scene pairs in two conditions; no independent search repetitions or held-out transfer.',
        'limitations': [
            'Refreshing an assignment changes downstream numerical targets; this is not a proof that an old variable caused the original failure.',
            'Simple endpoint continuation is the frozen implementation, including its limited support for dual-arm primitives.',
            'Historical control changes source action parameters as well as recovery; its contrast does not isolate a single mechanism.',
            'All extra queries and physical steps are included; equal ceilings do not imply identical realized costs.',
            'These fixed controls contain no newly generated recovery body and cannot establish a learned-code contribution.']})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root, proof, destination = (p.resolve() for p in (args.root, args.audit, args.out))
    if not root.is_relative_to(ROOT/'runs') or not all(p.is_relative_to(ROOT/'results') for p in (proof, destination)):
        raise ValueError('explicit repository evidence paths required')
    report = analyze(root, proof)
    write_new(destination, report)
    print({'paired_contrasts': len(report['paired_contrasts']),
           'factorial_cases': len(report['factorial_cases']),
           'combination_only_successes': sum(c['combination_only_success'] for c in report['factorial_cases'])})


if __name__ == '__main__':
    main()
