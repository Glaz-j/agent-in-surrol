"""Reconstruct joint pilot fitting, selection, native execution and paid costs."""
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
from repro.recovery_joint.evidence import paired_label
from repro.recovery_joint.compiler import body_digest
from repro.recovery_joint.applicability import fit
from repro.recovery_joint.portfolio import choose as portfolio_choose
from repro.adaptive_monitor.scenarios import specification
from scripts.run_monitor_factorial import NONE, FIXED
from scripts.report_monitor_factorial import need, pair_check
from scripts.report_recovery_ablation import summarize, paired
from scripts.run_recovery_joint_pilot import (verify, implementation, make_cases, input_objects, fixed_specs,
    make_apps, learned_specs, select_screen, SCREEN_ARMS)


def verify_row(out, label, case, row, app, policy, episodes, covered):
    path = label+'/'+case['id']
    need(path not in covered and path in episodes, 'duplicate or missing native episode')
    covered.add(path)
    dest = out/path
    job = read(dest.parent/(dest.name+'-job.json'))
    program = app['program']
    spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
    effective = None if app.get('kind') in ('original', 'ecm_original_fallback') else policy
    need(job['case'] == {'id': path, 'seed': case['seed'], 'condition': spec['condition']}, 'planned case differs')
    need(job['scenario_parameters'] == case['parameters'], 'planned physical condition differs')
    need(job['program'] == program and job['policy'] == effective, 'planned program or policy differs')
    result = read(dest/'result.json') if (dest/'result.json').exists() else None
    need(row['result_path'] == path+'/result.json' and row['result'] == result
         and row['receipt'] == read(dest/'receipt.json') and row['valid'] == episodes[path]['valid'],
         'native row binding differs')
    need(row['model_wall_s'] == (0 if result and result['model_calls'] == 0 else None), 'model cost differs')
    if result:
        need(result['model_calls'] == result['model_tokens'] == 0, 'unexpected model request')


def verify_matrix(out, label, cases, apps, policy, episodes, covered):
    rows = read(out/'matrices'/(label+'.json'))
    need(set(rows) == {c['id'] for c in cases}, 'matrix case coverage differs')
    for pid, app in apps.items():
        need(read(out/'applications'/label/f'{pid}.json') == app, 'compiled application differs')
    for c in cases:
        verify_row(out, label, c, rows[c['id']], apps[c['program']], policy, episodes, covered)
    return rows


def portfolio_events(out, rows, spec):
    if spec['kind'] != 'portfolio':
        return {'scope': 'baseline fallback; no learned portfolio', 'events': []}
    events = []
    for cid, row in rows.items():
        if not row['valid']:
            continue
        checkpoint = None
        for message in read((out/row['result_path']).parent/'native_runtime/messages.json'):
            if message.get('role') != 'tool':
                continue
            for line in json.loads(message['content']).get('stdout', '').splitlines():
                if line.startswith('EVOLUTION_CHECKPOINT '):
                    checkpoint = json.loads(line.split(' ', 1)[1])
                elif line.startswith('EVOLUTION_INTERVENTION '):
                    event = json.loads(line.split(' ', 1)[1])
                    need(checkpoint is not None, 'intervention without public checkpoint')
                    selected = portfolio_choose(spec['entries'], checkpoint['features'])
                    need(event['fired'] == (selected is not None), 'compiled learned trigger disagrees with model')
                    events.append({'case': cid, 'checkpoint': checkpoint['index'], 'selected_body': selected,
                                   'fired': event['fired'], 'steps': event['steps']})
    return {'events': events, 'scope': 'Trigger/predictor parity on observed native trajectories; selection inferred from identical compiled dispatcher.'}


def audit(out):
    m = verify(out)
    objects = read(out/'objects.json')
    need(objects == input_objects(), 'body or base provenance differs')
    parents = {i: read(out/'parents'/f'{i}.json') for i in range(13)}
    need(m['cases'] == make_cases(parents), 'case construction differs')
    cases = {s: [c for c in m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'screening')}
    terminal = read(out/'results.json')
    need(terminal['status'] == 'finished' and terminal['manifest_sha256'] == m['sha256'], 'terminal binding differs')
    execution = execution_audit(out, implementation())
    episodes = {e['path']: e for e in execution['episode_rows']}
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget == terminal['budget'] and budget['unsettled'] == 0 and budget['consumed']['model_call'] == 0,
         'unsettled or unexpected costs')
    need(len(list(out.rglob('*-job.json'))) == len(episodes) == budget['consumed']['rollout'], 'job/claim coverage differs')
    covered, records, training, control_reference = set(), {}, {}, None
    for body in objects['bodies']:
        name, code = body['id'], body['body']
        directory = out/'learning'/name
        record = records[name] = read(directory/'record.json')
        need(sha(directory/'record.json') == terminal['record_sha256'][name], 'training record binding differs')
        need(read(directory/'body.json') == {'body': code, 'body_sha256': body_digest(code), 'ref': body['ref']},
             'training body differs')
        apps = engine.applications(out, cases['development'], objects['base'], body['ref'], body=code, fixed_monitor='True')
        controls = verify_matrix(out, 'development/'+name+'/none', cases['development'], apps, NONE, episodes, covered)
        need(record['controls'] == controls, 'recorded controls differ')
        if control_reference is None:
            control_reference = controls
        else:
            for cid, row in controls.items():
                other = control_reference[cid]
                if row['valid'] and other['valid']:
                    pair_check(row['result'], other['result'])
                    for filename in ('actions.json', 'final_state.json'):
                        need(sha((out/row['result_path']).parent/filename) == sha((out/other['result_path']).parent/filename),
                             'unmonitored control behavior changed between bodies')
        plan = engine.probe_plan(out, cases['development'], controls)
        need(plan == read(directory/'probe-plan.json'), 'checkpoint coverage differs')
        probes = read(directory/'probes.json')
        need(len(probes) == len(plan), 'probe coverage differs')
        samples = []
        for job, probe in zip(plan, probes):
            c, point = job['case'], job['point']
            need(probe['case'] == c['id'] and probe['point'] == point, 'probe case/point differs')
            verify_row(out, f'development/{name}/probe-{point["index"]}', c, probe['row'], apps[c['program']],
                       job['policy'], episodes, covered)
            sample, reason = paired_label(out, c, apps[c['program']], code, point, controls[c['id']], probe['row'])
            need(sample == probe['sample'] and reason == probe['excluded_reason'], 'paired effect reconstruction differs')
            if sample is not None:
                samples.append(sample)
        need(samples == read(directory/'samples.json'), 'training sample set differs')
        complete = all(r['valid'] for r in controls.values()) and bool(samples) and len(samples) == len(probes) and all(p['row']['valid'] for p in probes)
        model = fit(samples, body_digest(code), **m['applicability_fit']) if complete else None
        need(record['status'] == ('fitted' if complete else 'incomplete_training') and record['model'] == model,
             'body fit or failure disposition differs')
        need(record['native_attempts'] == len(controls)+len(probes) and record['model_attempts'] == 0
             and record['retained_samples'] == len(samples) and record['excluded_samples'] == len(probes)-len(samples)
             and record['positive_samples'] == sum(s['value'] > 0 for s in samples), 'training accounting differs')
        if model is not None:
            need(read(directory/'model.json') == model, 'fitted model artifact differs')
        else:
            need(not (directory/'model.json').exists(), 'model exists despite invalid training')
        training[name] = {'status': record['status'], 'native_attempts': record['native_attempts'],
            'retained_samples': len(samples), 'excluded_samples': len(probes)-len(samples),
            'positive_samples': sum(s['value'] > 0 for s in samples),
            'positive_scene_clusters': len({s['cluster'] for s in samples if s['value'] > 0}),
            'success_gains': sum(not s['control_success'] and s['probe_success'] for s in samples),
            'success_regressions': sum(s['control_success'] and not s['probe_success'] for s in samples),
            'model_sha256': model['sha256'] if model else None}
    learned, dispositions = learned_specs(objects, records)
    calibration_specs = {'original': {'kind': 'baseline', 'name': 'original'}, **fixed_specs(objects), **learned}
    calibration = {name: verify_matrix(out, 'calibration/'+name, cases['calibration'],
        make_apps(out, cases['calibration'], objects, spec), FIXED, episodes, covered)
        for name, spec in calibration_specs.items()}
    plan = verify_seal(read(out/'screening-plan.json'))
    need(plan == select_screen(objects, records, calibration) and sha(out/'screening-plan.json') == terminal['screening_plan_sha256'],
         'calibration selection or frozen screening plan differs')
    need(set(plan['plans']) == set(terminal['screening_matrices']) == set(SCREEN_ARMS), 'screening arm coverage differs')
    screening = {}
    for name in SCREEN_ARMS:
        screening[name] = verify_matrix(out, 'screening/'+name, cases['screening'],
            make_apps(out, cases['screening'], objects, plan['plans'][name]), FIXED, episodes, covered)
        need(sha(out/'matrices/screening'/f'{name}.json') == terminal['screening_matrices'][name], 'screening matrix binding differs')
    need(covered == set(episodes), 'unaccounted native execution')
    events = {f'{split}/{name}': portfolio_events(out, rows[name], specs[name])
              for split, rows, specs in (('calibration', calibration, calibration_specs), ('screening', screening, plan['plans']))
              for name in ('fixed_library_learned', 'joint_learned')}
    complete = execution['invalid_executions'] == 0 and all(r['status'] == 'fitted' for r in records.values())
    comparisons = {f'{a} -> {b}': paired(screening[a], screening[b]) for a, b in
                   [('original', 'actions_simple'), ('actions_simple', 'joint_learned'),
                    ('fixed_library_learned', 'joint_learned'), ('generated_fixed', 'joint_learned')]}
    groups = {group: {name: summarize(out, {c['id']: rows[c['id']] for c in cases['screening'] if c['condition_group'] == group})
                     for name, rows in screening.items()} for group in ('clean', 'strong', 'novel')}
    withheld = [c for c in cases['screening'] if c['program'] in (3, 5, 7)]
    transfer = {name: summarize(out, {c['id']: rows[c['id']] for c in withheld}) for name, rows in screening.items()}
    return {'schema': 'recovery-joint-pilot-audit-v1', 'audit_valid': True, 'complete_valid': complete,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'training': training, 'calibration': {n: summarize(out, r) for n, r in calibration.items()},
        'fixed_selection': plan['fixed_selection'], 'learned_dispositions': dispositions,
        'screening': {n: summarize(out, r) for n, r in screening.items()}, 'paired_comparisons': comparisons,
        'condition_groups': groups, 'withheld_task_families': transfer, 'learned_trigger_events': events,
        'paid_native_costs': {'attempts': len(episodes), 'physical_steps': sum(e['steps'] or 0 for e in episodes.values()),
            'state_queries': sum(e['queries'] or 0 for e in episodes.values()), 'invalid_executions': execution['invalid_executions'],
            'unknown_cost_episodes': sum(e['steps'] is None or e['queries'] is None for e in episodes.values()),
            'new_model_requests': 0}, 'inherited_generation_cost': objects['inherited_generation_cost'],
        'execution_audit': {k: v for k, v in execution.items() if k not in ('episode_rows', 'model_results')},
        'scope': m['scope']}


def markdown(r):
    lines = ['# Exact recovery-body pilot', '', r['scope'], '',
             '| Screening arm | Successes | Valid / cases | Steps | Queries |', '|---|---:|---:|---:|---:|']
    for name, row in r['screening'].items():
        lines.append(f'| {name} | {row["successes"]} | {row["valid"]}/{row["cases"]} | {row["physical_steps"]} | {row["state_queries"]} |')
    lines += ['', 'All normal, strong and novel conditions are separated in the JSON audit. '
              'This 66-case screening is not the fresh final 10-task by 10-scene benchmark.', '',
              'Any baseline fallback is explicitly recorded in learned_dispositions. '
              'Pilot collection costs and the shared initial Astra generation cost are additional to deployment cost.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = audit(args.root.resolve())
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    if result['audit_valid']:
        with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as f:
            f.write(markdown(result))
    print(json.dumps({k: result[k] for k in ('audit_valid', 'complete_valid', 'paid_native_costs', 'message') if k in result}))
    return 0 if result.get('complete_valid') else 2


if __name__ == '__main__':
    raise SystemExit(main())
