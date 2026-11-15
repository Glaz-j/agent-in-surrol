"""Distinguish local rescue, library usage and complete validation outcomes.

This consumes a completed native audit. It adds no trial and never promotes
a selected body or a local positive label to a causal/generalization claim.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, digest, verify_seal
from repro.recovery_joint.compiler import body_digest
from repro.recovery_refinement import domain


def suffix_context_changes(control_points, probe_points, intervention_index):
    """Observed continuation changes, not the effects of a second intervention."""
    tables = [{p['index']: p for p in group} for group in (control_points, probe_points)]
    if any(len(table) != len(group) for table, group in zip(tables, (control_points, probe_points))):
        raise ValueError('duplicate source checkpoint')
    left, right = tables
    if intervention_index not in left or intervention_index not in right or left[intervention_index] != right[intervention_index]:
        raise ValueError('intervention does not share the same pre-state')
    changes = []
    for index in sorted(set(left) & set(right)):
        if index <= intervention_index:
            if left[index] != right[index]:
                raise ValueError('source context differs before intervention')
            continue
        a, b = left[index], right[index]
        fields = {name: [a['features'][i], b['features'][i]] for i, name in (
                  (0, 'reached'), (3, 'closed_jaw'), (4, 'cached_holding'), (7, 'two_arm_fraction'))
                  if a['features'][i] != b['features'][i]}
        if fields:
            changes.append({'checkpoint': index, 'changed_context': fields,
                            'control_remaining': a['remaining'], 'probe_remaining': b['remaining'],
                            'control_features': a['features'], 'probe_features': b['features']})
    return changes


def verified_training_episode(out, row):
    directory = (out/row['result_path']).parent
    if (not row['valid'] or sha(directory/'result.json') != row['receipt']['result_sha256']
            or read(directory/'result.json') != row['result'] or read(directory/'receipt.json') != row['receipt']):
        raise ValueError('training episode binding differs')
    mapping = row['result']['evidence_sha256']
    paths = [directory/'actions.json', directory/'final_state.json', *sorted((directory/'allocation/decisions').glob('*.json'))]
    for path in paths:
        if sha(path) != mapping[path.relative_to(directory).as_posix()]:
            raise ValueError('training continuation evidence drift')
    actual = {p.relative_to(directory).as_posix() for p in paths if p.parent.name == 'decisions'}
    expected = {name for name in mapping if name.startswith('allocation/decisions/')}
    if actual != expected:
        raise ValueError('training checkpoint coverage changed')
    return {'points': [read(directory/name)['checkpoint'] for name in sorted(expected)],
            'actions': read(directory/'actions.json'), 'final_state': read(directory/'final_state.json')}


def training_state_shifts(out, records, samples):
    result = {}
    for name, record in records.items():
        controls = {cid: verified_training_episode(out, row) for cid, row in record['controls'].items()}
        probes = read(out/'learning'/name/'probes.json')
        if [p['sample'] for p in probes] != samples[name]:
            raise ValueError('training probes differ from fitted label sequence')
        changes = []
        for probe in probes:
            cid, point, label = probe['case'], probe['point'], probe['sample']
            control = record['controls'][cid]
            if (label['control_result_path'] != control['result_path']
                    or label['probe_result_path'] != probe['row']['result_path']
                    or label['evidence_sha256'] != digest({'control': control['receipt'], 'probe': probe['row']['receipt']})
                    or label['id'].rsplit('/', 3)[1:] != [cid, str(point['index']), 'check']):
                raise ValueError('training point/receipt binding differs')
            left, right = controls[cid], verified_training_episode(out, probe['row'])
            if [p for p in left['points'] if p['index'] == point['index']] != [point]:
                raise ValueError('recorded intervention pre-state differs from control')
            if left['actions'][:point['step']] != right['actions'][:point['step']]:
                raise ValueError('training physical prefix differs')
            shifted = suffix_context_changes(left['points'], right['points'], point['index'])
            if shifted:
                changes.append({'case': cid, 'intervention_checkpoint': point['index'],
                    'control_success': label['control_success'], 'probe_success': label['probe_success'],
                    'paired_utility': label['value'], 'later_checkpoints': shifted,
                    'control_final': [{k: s[k] for k in ('holding', 'steps_left', 'goal_dist')} for s in left['final_state']],
                    'probe_final': [{k: s[k] for k in ('holding', 'steps_left', 'goal_dist')} for s in right['final_state']]})
        result[name] = changes
    return result


def training_diagnostics(bodies, samples):
    body_map = {b['id']: b for b in bodies}
    if len(body_map) != len(bodies) or set(samples) != set(body_map) or not {'fixed_simple', 'fixed_historical'} <= set(samples):
        raise ValueError('complete fixed and generated body evidence required')
    by_body, controls = {}, {}
    for name, rows in samples.items():
        table = {}
        for row in rows:
            parts = row['id'].rsplit('/', 3)
            h = body_digest(body_map[name]['body'])
            if (len(parts) != 4 or parts[0] != 'body-'+h or parts[3] != 'check'
                    or row['body_sha256'] != h or row['probe_monitor'] != 'True'
                    or row['continuation_policy'] != 'none'
                    or type(row['control_success']) is not bool or type(row['probe_success']) is not bool):
                raise ValueError('body-specific complete continuation labels required')
            key = (parts[1], int(parts[2]))
            if key in table:
                raise ValueError('duplicate body/checkpoint label')
            table[key] = row
            if key[0] in controls and controls[key[0]] != row['control_success']:
                raise ValueError('unmonitored scene outcome differs across bodies/checkpoints')
            controls[key[0]] = row['control_success']
        by_body[name] = table
    points = set(by_body['fixed_simple'])
    if not points or any(set(table) != points for table in by_body.values()):
        raise ValueError('same reachable checkpoint coverage required')
    fixed_points = {key for name in ('fixed_simple', 'fixed_historical')
                    for key, row in by_body[name].items() if row['probe_success']}
    fixed_scenes = {cid for cid, _ in fixed_points}
    result = {}
    for name, table in by_body.items():
        gains = {key for key, row in table.items() if not row['control_success'] and row['probe_success']}
        regressions = {key for key, row in table.items() if row['control_success'] and not row['probe_success']}
        only_here = gains-fixed_points
        result[name] = {
            'origin': body_map[name]['origin'], 'labels': len(table),
            'positive_utility_labels': sum(row['value'] > 0 for row in table.values()),
            'success_gain_points': [list(k) for k in sorted(gains)],
            'success_regression_points': [list(k) for k in sorted(regressions)],
            'gain_points_not_solved_by_fixed_bodies_at_same_checkpoint': [list(k) for k in sorted(only_here)],
            'those_scenes_solved_by_a_fixed_body_at_another_checkpoint': sorted({cid for cid, _ in only_here} & fixed_scenes),
            'gain_scenes_unsolved_by_any_tested_fixed_single_intervention': sorted({cid for cid, _ in gains}-fixed_scenes),
            'scope': 'Training single-intervention continuations only; not a complete deployed-policy comparison.'}
    return result


def validation_diagnostics(matrices, events, bodies):
    if set(matrices) != set(domain.ARMS) or set(events) != set(domain.ARMS):
        raise ValueError('all six validation arms required')
    cases = set(matrices['simple'])
    if not cases or any(set(rows) != cases for rows in matrices.values()):
        raise ValueError('complete common validation cases required')
    for rows in matrices.values():
        for row in rows.values():
            result = row.get('result')
            if (not row.get('valid') or not isinstance(result, dict) or type(result.get('success')) is not bool
                    or any(type(result.get(k)) is not int or result[k] < 0 for k in ('env_steps', 'public_state_queries'))):
                raise ValueError('valid complete native results and costs required')
    origins = {b['id']: b['origin'] for b in bodies}
    summary = {}
    for arm, rows in matrices.items():
        group = events[arm]
        for e in group:
            if (e['case'] not in cases or e['matches'] is not True
                    or type(e['steps']) is not int or e['steps'] < 0
                    or (e['chosen'] is not None and e['chosen'] not in origins)
                    or (e['steps'] > 0 and e['chosen'] is None)):
                raise ValueError('audited matching body events required')
        if len({(e['case'], e['checkpoint']) for e in group}) != len(group):
            raise ValueError('duplicate validation body event')
        new_cases = sorted({e['case'] for e in group if e['steps'] > 0 and
                            origins.get(e['chosen']) in ('matched', 'no_new_feedback')})
        unique = sorted(cid for cid in cases if rows[cid]['result']['success'] and
                        not any(matrices[ref][cid]['result']['success'] for ref in ('simple', 'fixed_library')))
        summary[arm] = {
            'cases': len(rows), 'successes': sum(r['result']['success'] for r in rows.values()),
            'physical_steps': sum(r['result']['env_steps'] for r in rows.values()),
            'state_queries': sum(r['result']['public_state_queries'] for r in rows.values()),
            'selected_body_counts': dict(Counter(e['chosen'] or 'continue' for e in group)),
            'positive_step_body_counts': dict(Counter(e['chosen'] for e in group if e['steps'] > 0)),
            'selected_zero_step_body_counts': dict(Counter(e['chosen'] for e in group if e['chosen'] is not None and e['steps'] == 0)),
            'new_body_positive_step_cases': new_cases,
            'gains_over_both_fixed_references': unique,
            'gains_cooccurring_with_new_body_execution': sorted(set(unique) & set(new_cases)),
            'paired': {ref: {
                'gains': sorted(cid for cid in cases if rows[cid]['result']['success'] and not matrices[ref][cid]['result']['success']),
                'regressions': sorted(cid for cid in cases if matrices[ref][cid]['result']['success'] and not rows[cid]['result']['success'])
            } for ref in ('simple', 'fixed_library')},
        }
    return summary


def analyze(out, audit_path):
    proof, terminal = read(audit_path), read(out/'results.json')
    manifest = verify_seal(read(out/'manifest.json'))
    if (proof['schema'] != 'recovery-refined-body-prefix-audit-v1'
            or not proof['audit_valid'] or not proof['complete_valid']
            or proof['terminal_sha256'] != sha(out/'results.json')
            or proof['manifest_sha256'] != manifest['sha256']
            or terminal['manifest_sha256'] != manifest['sha256']
            or proof['auditor_sha256'] != sha(ROOT/'scripts/report_recovery_refined_body_prefix.py')):
        raise ValueError('completed valid matching native prefix audit required')
    for rel, expected in manifest['inputs'].items():
        if sha(out/rel) != expected:
            raise ValueError('frozen native input drift')
    objects = read(out/'objects.json')
    samples, training_records = {}, {}
    for body in objects['bodies']:
        name = body['id']
        directory = out/'learning'/name
        if sha(directory/'record.json') != terminal['record_sha256'][name]:
            raise ValueError('training record drift')
        record = training_records[name] = read(directory/'record.json')
        rows = read(directory/'samples.json')
        if record['status'] != 'fitted' or digest(rows) != record['model']['samples_sha256']:
            raise ValueError('training labels differ from audited fit')
        samples[name] = rows
    if sha(out/'gate-plan.json') != terminal['gate_plan_sha256']:
        raise ValueError('validation plan drift')
    plan = verify_seal(read(out/'gate-plan.json'))
    matrices, event_groups, action_hashes = {}, {}, {}
    for arm in domain.ARMS:
        path = out/'matrices/gate'/f'{arm}.json'
        if sha(path) != terminal['gate_matrices'][arm]:
            raise ValueError('validation matrix drift')
        rows = matrices[arm] = read(path)
        action_hashes[arm] = {}
        for cid, row in rows.items():
            directory = (out/row['result_path']).parent
            if (not row['valid'] or sha(directory/'result.json') != row['receipt']['result_sha256']
                    or read(directory/'result.json') != row['result']
                    or read(directory/'receipt.json') != row['receipt']):
                raise ValueError('native result binding differs')
            for filename in ('actions.json', 'native_runtime/messages.json', 'final_state.json'):
                if sha(directory/filename) != row['result']['evidence_sha256'][filename]:
                    raise ValueError('native raw evidence drift')
            action_hashes[arm][cid] = row['result']['evidence_sha256']['actions.json']
        group = event_groups[arm] = domain.body_events(out, rows, plan['specs'][arm])
        if group != proof['body_events'][arm]:
            raise ValueError('native body events differ from audit')
    validation = validation_diagnostics(matrices, event_groups, objects['bodies'])
    for arm, summary in validation.items():
        summary['identical_action_trajectories'] = {ref: sum(action_hashes[arm][cid] == action_hashes[ref][cid]
                                                          for cid in matrices[arm])
                                                   for ref in ('simple', 'fixed_library')}
    return {'schema': 'recovery-refined-body-prefix-mechanism-v1', 'audit_sha256': sha(audit_path),
            'manifest_sha256': manifest['sha256'], 'terminal_sha256': sha(out/'results.json'),
            'analyzer_sha256': sha(__file__), 'training': training_diagnostics(objects['bodies'], samples),
            'observed_training_suffix_context_shifts': training_state_shifts(out, training_records, samples),
            'validation': validation, 'expansion_decisions': proof['expansion_decisions'],
            'new_native_attempts': 0, 'new_model_calls': 0,
            'scope': 'Exposed development evidence only. New-body invocation cooccurring with a gain is '
                     'a screening signal, not causal attribution: changed selection of older bodies may '
                     'also contribute. Positive results require body-removal and trigger controls plus '
                     'held-out transfer. Local paired rescues are separated from complete validation gains. '
                     'Later context changes are observed consequences of one intervention, not measured '
                     'effects of a second recovery or proof that sequential training will improve performance.'}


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
    print(json.dumps({'validation': result['validation'], 'new_native_attempts': 0, 'new_model_calls': 0}))


if __name__ == '__main__':
    main()
