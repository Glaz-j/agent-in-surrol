"""Audit conditional ten-seed training and separately reported final conditions."""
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
from repro.recovery_extension.training import merge
from scripts.report_recovery_joint_pilot import verify_row, verify_matrix
from scripts.report_monitor_factorial import need, pair_check
from scripts.run_monitor_factorial import NONE, FIXED
from scripts.run_recovery_refined_body_extension import verify, implementation, admission, phase_evidence


def summarize(matrices, cases):
    summary = {}
    for arm, rows in matrices.items():
        if set(rows) != {c['id'] for c in cases}:
            raise ValueError('complete reporting denominator required')
        groups = {}
        for group in sorted({c['condition_group'] for c in cases}):
            ids = [c['id'] for c in cases if c['condition_group'] == group]
            selected = [rows[cid] for cid in ids]
            known = [r['result'] for r in selected if r['result'] is not None]
            groups[group] = {
                'cases': len(ids), 'valid_cases': sum(r['valid'] for r in selected),
                'successes': sum(bool(r['valid'] and r['result']['success']) for r in selected),
                'known_physical_steps': sum(r.get('env_steps') or 0 for r in known),
                'known_state_queries': sum(r.get('public_state_queries') or 0 for r in known),
                'unknown_cost_cases': sum(r['result'] is None or any(r['result'].get(k) is None
                                          for k in ('env_steps', 'public_state_queries')) for r in selected),
                'paired': {ref: {
                    'valid_pairs': sum(rows[cid]['valid'] and matrices[ref][cid]['valid'] for cid in ids),
                    'gains': [cid for cid in ids if rows[cid]['valid'] and matrices[ref][cid]['valid']
                              and rows[cid]['result']['success'] and not matrices[ref][cid]['result']['success']],
                    'regressions': [cid for cid in ids if rows[cid]['valid'] and matrices[ref][cid]['valid']
                                    and matrices[ref][cid]['result']['success'] and not rows[cid]['result']['success']]
                } for ref in ('simple', 'fixed_library')},
            }
        summary[arm] = groups
    return summary


def audit(out):
    m = verify(out)
    terminal, objects, source = read(out/'results.json'), read(out/'objects.json'), read(out/'source-run.json')
    prefix = ROOT/source['root']
    old, proof = admission(prefix, ROOT/source['audit_path'])
    need(old['sha256'] == m['prefix_manifest_sha256'] and old['cases'] == m['cases'], 'reserved case plan differs')
    need(objects == read(prefix/'objects.json'), 'recovery bodies or fixed base differ')
    need(source['prefix_native_costs'] == proof['new_native_costs'] and source['inherited_costs'] == proof['inherited_costs'],
         'inherited costs differ')
    parents = {pid: read(out/'parents'/f'{pid}.json') for pid in range(13)}
    need(domain.cases(parents) == m['cases'], 'case construction differs')
    need(terminal['status'] == 'finished_extension' and terminal['manifest_sha256'] == m['sha256']
         and terminal['final_screening_complete'], 'extension terminal differs')
    need(set(terminal['record_sha256']) == set(terminal['combined_record_sha256']) == {b['id'] for b in objects['bodies']},
         'body training record coverage differs')
    execution = execution_audit(out, implementation())
    episodes = {e['path']: e for e in execution['episode_rows']}
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget == terminal['budget'] and not budget['unsettled'] and not budget['consumed']['model_call'], 'extension budget differs')
    need(len(episodes) == budget['consumed']['rollout'] == len(list(out.rglob('*-job.json'))), 'native attempt coverage differs')
    train = [c for c in m['cases'] if c['phase'] == 'extension']
    covered, records, samples = set(), {}, {}
    control_reference = None
    for body in objects['bodies']:
        name, code = body['id'], body['body']
        directory = out/'learning'/name
        record = records[name] = read(directory/'record.json')
        need(sha(directory/'record.json') == terminal['record_sha256'][name], 'training record changed')
        need(read(directory/'body.json') == {'body': code, 'body_sha256': body_digest(code), 'ref': body['ref']}, 'body input changed')
        try:
            apps = engine.applications(out, train, objects['base'], body['ref'], body=code, fixed_monitor='True')
            for app in apps.values():
                training_contract(app, code)
        except (ValueError, TypeError, SyntaxError) as exc:
            need(record == {'status': 'compilation_rejected', 'body_sha256': body_digest(code),
                            'error_type': type(exc).__name__, 'model': None, 'native_attempts': 0}, 'rejection disposition differs')
            samples[name] = []
            continue
        controls = verify_matrix(out, 'development/'+name+'/none', train, apps, NONE, episodes, covered)
        need(record['controls'] == controls, 'training control differs')
        if control_reference is None:
            control_reference = controls
        else:
            for cid, row in controls.items():
                reference = control_reference[cid]
                if row['valid'] and reference['valid']:
                    pair_check(row['result'], reference['result'])
                    for filename in ('actions.json', 'final_state.json'):
                        need(sha((out/row['result_path']).parent/filename) == sha((out/reference['result_path']).parent/filename),
                             'unmonitored body controls differ')
        plan = engine.probe_plan(out, train, controls)
        probes = read(directory/'probes.json')
        need(plan == read(directory/'probe-plan.json') and len(plan) == len(probes), 'training checkpoint coverage differs')
        rows = []
        for job, probe in zip(plan, probes):
            case, point = job['case'], job['point']
            need(probe['case'] == case['id'] and probe['point'] == point, 'probe case or checkpoint changed')
            verify_row(out, f'development/{name}/probe-{point["index"]}', case, probe['row'], apps[case['program']],
                       job['policy'], episodes, covered)
            value, reason = paired_label(out, case, apps[case['program']], code, point, controls[case['id']], probe['row'])
            need(value == probe['sample'] and reason == probe['excluded_reason'], 'paired effect differs')
            if value is not None:
                rows.append(value)
        need(rows == read(directory/'samples.json'), 'stored labels differ')
        complete = all(r['valid'] for r in controls.values()) and bool(rows) and len(rows) == len(probes) and all(p['row']['valid'] for p in probes)
        model = fit(rows, body_digest(code), **m['applicability_fit']) if complete else None
        need(record['status'] == ('fitted' if complete else 'incomplete_training') and record['model'] == model, 'extension fit differs')
        need(record['native_attempts'] == len(controls)+len(probes) and record['model_attempts'] == 0
             and record['retained_samples'] == len(rows) and record['excluded_samples'] == len(probes)-len(rows)
             and record['positive_samples'] == sum(r['value'] > 0 for r in rows), 'training accounting differs')
        if model is not None:
            need(read(directory/'model.json') == model, 'phase model differs')
        else:
            need(not (directory/'model.json').exists(), 'unfitted body has model')
        samples[name] = rows
    pr, ps = phase_evidence(prefix, objects['bodies'], read(prefix/'results.json'))
    merged, merged_samples = merge(objects, m['cases'], pr, ps, records, samples, m['applicability_fit'])
    for name, record in merged.items():
        d = out/'combined'/name
        need(sha(d/'record.json') == terminal['combined_record_sha256'][name]
             and read(d/'record.json') == record and read(d/'samples.json') == merged_samples[name], 'ten-seed merged evidence differs')
    all_fitted = all(r['status'] == 'fitted' for r in merged.values())
    need(terminal['full_ten_seed_training_complete'] == all_fitted, 'ten-seed completion flag differs')
    specs = domain.libraries(objects, merged, merged_samples)
    plan = verify_seal(read(out/'deployment-plan.json'))
    need(sha(out/'deployment-plan.json') == terminal['deployment_plan_sha256'] and plan['specs'] == specs
         and plan['ref'] == m['deployment_ref'] and plan['calibration_rule'] == m['calibration_rule'], 'deployment plan differs')
    deployed = [c for c in m['cases'] if c['phase'] in ('calibration', 'screening')]
    apps = {arm: domain.applications(out, deployed, objects, specs[arm], m['deployment_ref'], arm) for arm in domain.ARMS}
    need(plan['program_sha256'] == {arm: {str(pid): app['program']['sha256'] for pid, app in group.items()}
                                   for arm, group in apps.items()}, 'sealed deployment programs differ')
    need(set(terminal['matrices']) == {phase+'/'+arm for phase in ('calibration', 'screening') for arm in domain.ARMS},
         'final matrix coverage differs')
    summaries, events = {}, {}
    for phase in ('calibration', 'screening'):
        cases = [c for c in deployed if c['phase'] == phase]
        pids = {c['program'] for c in cases}
        matrices = {}
        for arm in domain.ARMS:
            label = phase+'/'+arm
            need(sha(out/'matrices'/(label+'.json')) == terminal['matrices'][label], 'final matrix changed')
            matrices[arm] = verify_matrix(out, label, cases, {pid: apps[arm][pid] for pid in pids}, FIXED, episodes, covered)
            events[label] = domain.body_events(out, matrices[arm], specs[arm])
        for rows in matrices.values():
            for cid, row in rows.items():
                reference = matrices['simple'][cid]
                if row['valid'] and reference['valid']:
                    pair_check(row['result'], reference['result'])
        summaries[phase] = summarize(matrices, cases)
    need(covered == set(episodes), 'unaccounted native attempt')
    unknown = sum(e['steps'] is None or e['queries'] is None for e in episodes.values())
    complete = all_fitted and not execution['invalid_executions'] and not unknown and all(e['matches'] for group in events.values() for e in group)
    return {'schema': 'recovery-refined-body-extension-audit-v1', 'audit_valid': True, 'complete_valid': complete,
            'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
            'combined_training': merged, 'results_by_condition': summaries, 'body_events': events,
            'new_native_costs': {'attempts': len(episodes), 'physical_steps': sum(e['steps'] or 0 for e in episodes.values()),
                                 'state_queries': sum(e['queries'] or 0 for e in episodes.values()),
                                 'unknown_cost_episodes': unknown, 'invalid_executions': execution['invalid_executions'], 'model_requests': 0},
            'prefix_native_costs': source['prefix_native_costs'], 'inherited_costs': source['inherited_costs'],
            'full_ten_seed_training_complete': all_fitted, 'final_screening_complete': True,
            'execution_audit': {k: v for k, v in execution.items() if k not in ('episode_rows', 'model_results')}, 'scope': m['scope']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.root.resolve())
    write_new(args.out, result)
    print(json.dumps({k: result[k] for k in ('complete_valid', 'results_by_condition', 'new_native_costs')}))
    return 0 if result['complete_valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
