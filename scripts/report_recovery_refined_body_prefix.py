"""Reconstruct revised-body labels, library decisions and the expansion gate."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.recovery_search.execution_audit import audit as execution_audit
from repro.recovery_joint import engine
from repro.recovery_joint.compiler import body_digest
from repro.recovery_joint.evidence import paired_label, training_contract
from repro.recovery_joint.applicability import fit
from repro.recovery_refinement import domain
from repro.recovery_refinement.gate import decide
from scripts.report_recovery_joint_pilot import verify_row, verify_matrix
from scripts.report_monitor_factorial import need, pair_check
from scripts.run_monitor_factorial import NONE, FIXED
from scripts.run_recovery_refined_body_prefix import verify, implementation, input_objects


def audit(out):
    m = verify(out)
    terminal, objects = read(out/'results.json'), read(out/'objects.json')
    need(objects == input_objects(), 'refined bodies or shared base changed')
    parents = {i: read(out/'parents'/f'{i}.json') for i in range(13)}
    need(domain.cases(parents) == m['cases'], 'reserved case plan changed')
    need(terminal['status'] == 'finished_prefix' and terminal['manifest_sha256'] == m['sha256'], 'prefix terminal differs')
    need(not terminal['full_ten_seed_training_complete'] and not terminal['final_screening_complete'], 'prefix mislabels full completion')
    execution = execution_audit(out, implementation())
    episodes = {e['path']: e for e in execution['episode_rows']}
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget == terminal['budget'] and not budget['unsettled'] and not budget['consumed']['model_call'], 'prefix accounting differs')
    need(len(episodes) == budget['consumed']['rollout'] == len(list(out.rglob('*-job.json'))), 'native attempt coverage differs')
    train = [c for c in m['cases'] if c['phase'] == 'prefix']
    gate = [c for c in m['cases'] if c['phase'] == 'gate']
    covered, records, all_samples, training = set(), {}, {}, {}
    control_reference = None
    need(set(terminal['record_sha256']) == {b['id'] for b in objects['bodies']}, 'body record coverage differs')
    need(set(terminal['gate_matrices']) == set(domain.ARMS), 'gate matrix coverage differs')
    for body in objects['bodies']:
        name, code = body['id'], body['body']
        directory = out/'learning'/name
        record = records[name] = read(directory/'record.json')
        need(sha(directory/'record.json') == terminal['record_sha256'][name], 'body record changed')
        need(read(directory/'body.json') == {'body': code, 'body_sha256': body_digest(code), 'ref': body['ref']}, 'body bytes differ')
        try:
            apps = engine.applications(out, train, objects['base'], body['ref'], body=code, fixed_monitor='True')
            for app in apps.values():
                training_contract(app, code)
        except (ValueError, SyntaxError, TypeError) as exc:
            expected = {'status': 'compilation_rejected', 'body_sha256': body_digest(code),
                        'error_type': type(exc).__name__, 'model': None, 'native_attempts': 0}
            need(record == expected, 'compilation failure disposition changed')
            all_samples[name] = []
            training[name] = {'status': record['status'], 'native_attempts': 0}
            continue
        controls = verify_matrix(out, 'development/'+name+'/none', train, apps, NONE, episodes, covered)
        need(record['controls'] == controls, 'body controls changed')
        if control_reference is None:
            control_reference = controls
        else:
            for cid, row in controls.items():
                other = control_reference[cid]
                if row['valid'] and other['valid']:
                    pair_check(row['result'], other['result'])
                    for filename in ('actions.json', 'final_state.json'):
                        need(sha((out/row['result_path']).parent/filename) == sha((out/other['result_path']).parent/filename),
                             'unmonitored control differs across bodies')
        plan = engine.probe_plan(out, train, controls)
        probes = read(directory/'probes.json')
        need(plan == read(directory/'probe-plan.json') and len(probes) == len(plan), 'body checkpoint coverage differs')
        samples = []
        for job, probe in zip(plan, probes):
            case, point = job['case'], job['point']
            need(probe['case'] == case['id'] and probe['point'] == point, 'body probe changed')
            verify_row(out, f'development/{name}/probe-{point["index"]}', case, probe['row'], apps[case['program']],
                       job['policy'], episodes, covered)
            sample, reason = paired_label(out, case, apps[case['program']], code, point, controls[case['id']], probe['row'])
            need(sample == probe['sample'] and reason == probe['excluded_reason'], 'body effect reconstruction differs')
            if sample is not None:
                samples.append(sample)
        need(samples == read(directory/'samples.json'), 'body samples changed')
        complete = all(r['valid'] for r in controls.values()) and bool(samples) and len(samples) == len(probes) and all(p['row']['valid'] for p in probes)
        model = fit(samples, body_digest(code), **m['applicability_fit']) if complete else None
        need(record['status'] == ('fitted' if complete else 'incomplete_training') and record['model'] == model,
             'revised body fit differs')
        need(record['native_attempts'] == len(controls)+len(probes) and record['model_attempts'] == 0
             and record['retained_samples'] == len(samples) and record['excluded_samples'] == len(probes)-len(samples)
             and record['positive_samples'] == sum(s['value'] > 0 for s in samples), 'body cost/label counts differ')
        if model is not None:
            need(read(directory/'model.json') == model, 'stored body model differs')
        else:
            need(not (directory/'model.json').exists(), 'unfitted body has a model')
        all_samples[name] = samples
        training[name] = {'status': record['status'], 'native_attempts': record['native_attempts'],
                          'positive_samples': sum(s['value'] > 0 for s in samples),
                          'positive_clusters': len({s['cluster'] for s in samples if s['value'] > 0}),
                          'success_gains': sum(not s['control_success'] and s['probe_success'] for s in samples),
                          'success_regressions': sum(s['control_success'] and not s['probe_success'] for s in samples)}
    specs = domain.libraries(objects, records, all_samples)
    plan = verify_seal(read(out/'gate-plan.json'))
    need(plan['specs'] == specs and sha(out/'gate-plan.json') == terminal['gate_plan_sha256'], 'validation plan changed')
    apps = {arm: domain.applications(out, gate, objects, specs[arm], plan['ref'], arm) for arm in domain.ARMS}
    need(plan['program_sha256'] == {arm: {str(pid): app['program']['sha256'] for pid, app in group.items()}
                                   for arm, group in apps.items()}, 'validation controller changed')
    matrices = {arm: verify_matrix(out, 'gate/'+arm, gate, apps[arm], FIXED, episodes, covered) for arm in domain.ARMS}
    for arm in domain.ARMS:
        need(sha(out/'matrices/gate'/f'{arm}.json') == terminal['gate_matrices'][arm], 'validation matrix changed')
        for cid, row in matrices[arm].items():
            reference = matrices['simple'][cid]
            if row['valid'] and reference['valid']:
                pair_check(reference['result'], row['result'])
    need(covered == set(episodes), 'unaccounted native prefix execution')
    events = {arm: domain.body_events(out, rows, specs[arm]) for arm, rows in matrices.items()}
    all_valid = (execution['invalid_executions'] == 0 and all(r['status'] == 'fitted' for r in records.values())
                 and all(e['matches'] for group in events.values() for e in group))
    decisions = {}
    for arm, origin in (('matched_library', 'matched'), ('no_new_feedback_library', 'no_new_feedback')):
        new_ids = [b['id'] for b in objects['bodies'] if b['origin'] == origin]
        decisions[arm] = decide(matrices[arm], {a: matrices[a] for a in ('simple', 'fixed_library')},
                                events[arm], new_ids, training_valid=all_valid,
                                minimum_step_reduction=m['gate_step_reduction'])
    return {'schema': 'recovery-refined-body-prefix-audit-v1', 'audit_valid': True, 'complete_valid': all_valid,
            'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
            'training': training, 'validation': {a: {'successes': sum(r['valid'] and r['result']['success'] for r in rows.values()),
                                                   'cases': len(rows)} for a, rows in matrices.items()},
            'body_events': events, 'expansion_decisions': decisions,
            'expand_both_feedback_arms': any(d['eligible'] for d in decisions.values()),
            'new_native_costs': {'attempts': len(episodes), 'physical_steps': sum(e['steps'] or 0 for e in episodes.values()),
                                 'state_queries': sum(e['queries'] or 0 for e in episodes.values()),
                                 'unknown_cost_episodes': sum(e['steps'] is None or e['queries'] is None for e in episodes.values()),
                                 'invalid_executions': execution['invalid_executions'], 'model_requests': 0},
            'generation_dispositions': objects['generation_dispositions'], 'inherited_costs': objects['inherited_costs'],
            'full_ten_seed_training_complete': False, 'final_screening_complete': False,
            'execution_audit': {k: v for k, v in execution.items() if k not in ('episode_rows', 'model_results')},
            'scope': m['scope']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.root.resolve())
    write_new(args.out, result)
    print(json.dumps({k: result[k] for k in ('complete_valid', 'validation', 'expand_both_feedback_arms', 'new_native_costs')}))
    return 0 if result['complete_valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
