"""Reconstruct the 660 fixed full-program controls, including prior provenance.

All validation is read-only. Rechecking earlier traces never executes physics or
calls a model, and the 480 historical episodes remain separate from new costs.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts.run_adaptive_monitor_controls import implementation, check_bank, check_application, summarize, ARMS
from scripts.report_repair_transfer_controls import ControlAudit
from scripts.report_monitor_factorial import need
from repro.program_learning.artifacts import read, write_new, sha, digest, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.monitor_learning.learning import runtime_valid
from repro.adaptive_monitor.scenarios import specification
from repro.efficiency.scenarios import transformed_action


def audit(out):
    m = verify_seal(read(out/'manifest.json'))
    need(m['implementation'] == implementation(), 'implementation drift')
    need(m['arms'] == list(ARMS) and m['limits'] == {'rollout': 660, 'model_call': 0}, 'fixed protocol differs')
    for p, h in m['inputs'].items(): need(sha(out/p) == h, 'frozen input drift')
    for p, h in m['external_inputs'].items(): need(sha(ROOT/p) == h, 'external evidence drift')
    source = ROOT/m['source_study']
    old = ControlAudit(source).run()
    need(old == read(ROOT/m['source_audit']), 'historical generation/control audit differs')
    monitor = ROOT/m['monitor_study']
    mm = verify_seal(read(monitor/'manifest.json'))
    need(mm['sha256'] == m['monitor_manifest_sha256'], 'monitor protocol differs')
    need(m['cases'] == [c for c in mm['cases'] if c['split'] == 'evaluation'], 'monitor cases differ')
    parents = {i: read(out/'parents'/f'{i}.json') for i in range(3, 13)}
    check_bank(m['cases'], parents)
    prior_costs = {}
    for arm in ARMS:
        models = [r for r in old['model_results'] if r['path'].startswith('search/'+arm+'/')]
        prior_costs[arm] = {'model_requests': len(models),
            'known_tokens': sum(r['tokens']['total_tokens'] for r in models if r['tokens']),
            'unknown_token_requests': sum(r['tokens'] is None for r in models),
            'model_request_seconds': sum(r['wall_s'] for r in models)}
    need(read(out/'historical-generation-costs.json') == prior_costs, 'historical cost attribution differs')
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget['consumed'] == m['limits'] and budget['unsettled'] == 0, 'incomplete physical budget')
    entries = {e['claim']['sha256']: e for e in budget['attempts']}
    seen, expected_jobs, expected_apps = set(), set(), set()
    episodes, scores = [], {}
    for arm in ARMS:
        programs = {}
        for i, parent in parents.items():
            need(parent == read(source/'parents'/f'{i}.json') == read(monitor/'parents'/f'{i}.json'), 'paired source differs')
            path = out/'applications'/arm/f'p{i}.json'
            app = read(path)
            need(app == read(source/'applications'/arm/f'p{i}.json'), 'historical application changed')
            check_application(parent, app)
            programs[i] = app['program']
            expected_apps.add(path)
        rows = {}
        for c in m['cases']:
            program = programs[c['program']]
            dest = out/'evaluation'/arm/c['id']
            jp = dest.parent/(dest.name+'-job.json')
            expected_jobs.add(jp)
            job = read(jp)
            claim = verify_seal(job['claim'])
            h = claim['sha256']
            need(h in entries and h not in seen and entries[h]['claim'] == claim, 'unpaid or duplicate physical attempt')
            seen.add(h)
            settlement = entries[h]['receipt']
            spec = specification(c['parameters'], program['task'], program['max_episode_steps'])
            case = {'id': dest.relative_to(out).as_posix(), 'seed': c['seed'], 'condition': spec['condition']}
            expected_job = {'program': program, 'case': case, 'policy': None, 'scenario_parameters': c['parameters'],
                'implementation': m['implementation'], 'manifest_sha256': m['sha256'], 'claim': claim,
                'out': dest.relative_to(ROOT).as_posix(), 'budget_path': (out/'budget').relative_to(ROOT).as_posix(),
                'budget_limits': m['limits'], 'budget_owner': m['budget_owner'], 'model_timeout_s': m['model_timeout_s']}
            need(job == expected_job, 'physical execution inputs differ')
            need(claim['proposal_sha256'] == digest({'program': program['sha256'], 'case': case,
                'policy': None, 'scenario_sha256': digest(spec)}), 'physical claim inputs differ')
            process = read(dest/'process.json')
            r = read(dest/'result.json') if (dest/'result.json').exists() else None
            valid = runtime_valid(dest, r, process)
            need(not list((dest/'allocation').rglob('*')), 'unexpected online allocation artifacts')
            rec = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
                'result_sha256': sha(dest/'result.json') if r else None, 'valid': valid, 'model_result_hashes': {}}
            need(read(dest/'receipt.json') == rec and settlement['evidence_sha256'] == sha(dest/'receipt.json'), 'execution receipt differs')
            costs = {'env_steps': r.get('env_steps') if r else None,
                'public_state_queries': r.get('public_state_queries') if r else None,
                'episode_wall_s_including_model_wait': r.get('total_wall_s') if r else None}
            need(settlement['costs'] == costs, 'paid cost differs')
            need(settlement['status'] == (('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'), 'execution disposition differs')
            if r:
                for p, value in r['evidence_sha256'].items(): need(sha(dest/p) == value, 'native evidence drift')
                need(r['id'] == case['id'] and r['seed'] == c['seed'] and r['condition'] == spec['condition'], 'result case differs')
                need(read(dest/'program.json') == program and r['program_sha256'] == program['sha256'], 'native program differs')
                need(r['task'] == program['task'] and r['source'] == program['source']
                     and r['max_episode_steps'] == program['max_episode_steps'], 'result task contract differs')
                need(read(dest/'scenario.json') == spec and r['scenario_sha256'] == digest(spec), 'native scenario differs')
                need(r['implementation_sha256'] == digest(m['implementation']) and read(dest/'implementation.json') == m['implementation'], 'native implementation differs')
                need(r['response_sequence_sha256'] == digest(program['responses']), 'source sequence differs')
                need(r['model_calls'] == r['model_tokens'] == 0, 'unexpected model call')
                if 'env_steps' in r:
                    actions = read(dest/'actions.json')
                    need(r['env_steps'] == len(actions) <= program['max_episode_steps'], 'action count/horizon differs')
                    need([v['step'] for v in actions] == list(range(len(actions))), 'physical clock differs')
                    for action in actions:
                        need(np.array_equal(transformed_action(action['requested'], action['step'], spec), action['applied']), 'applied physical perturbation differs')
                    need(r['public_state_queries'] == sum(x['name'] == 'view_env_state' for x in read(dest/'public_trace.json')), 'query count differs')
                if valid:
                    assistants = [v for v in read(dest/'native_runtime/messages.json') if v.get('role') == 'assistant']
                    need(assistants == program['responses'], 'native source dispatch differs')
            rows[c['id']] = {'result': r, 'valid': valid, 'receipt': rec, 'model_wall_s': 0 if r else None,
                            'result_path': (dest/'result.json').relative_to(out).as_posix()}
            episodes.append({'path': dest.relative_to(out).as_posix(), 'arm': arm, 'case': c['id'], 'task': program['task'],
                'condition_group': c['condition_group'], 'valid': valid, 'success': bool(valid and r['success']),
                'steps': costs['env_steps'], 'queries': costs['public_state_queries']})
        need(read(out/'matrices/evaluation'/(arm+'.json')) == rows, 'matrix differs')
        scores[arm] = summarize(rows, m['cases'])
    need(seen == set(entries) and len(episodes) == 660, 'unaccounted attempts')
    need(set(out.rglob('*-job.json')) == expected_jobs, 'unexpected execution jobs')
    need(set((out/'applications').rglob('*.json')) == expected_apps, 'application coverage differs')
    need(set((out/'matrices').rglob('*.json')) == {out/'matrices/evaluation'/(arm+'.json') for arm in ARMS}, 'matrix coverage differs')
    expected_report = {'schema': 'adaptive-monitor-whole-program-control-results-v1', 'status': 'finished',
        'manifest_sha256': m['sha256'], 'scores': scores, 'budget': budget,
        'historical_generation_costs_sha256': sha(out/'historical-generation-costs.json')}
    need(read(out/'results.json') == expected_report, 'terminal report differs')
    return {'schema': 'adaptive-monitor-whole-program-control-audit-v1', 'audit_valid': True, 'complete_valid': True,
        'manifest_sha256': m['sha256'], 'results_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'physical_attempts': len(episodes), 'invalid_executions': sum(not e['valid'] for e in episodes),
        'model_attempts': 0, 'known_tokens': 0, 'unknown_token_attempts': 0,
        'simulation_steps': sum(e['steps'] or 0 for e in episodes), 'state_queries': sum(e['queries'] or 0 for e in episodes),
        'scores': scores, 'historical_generation_costs': prior_costs, 'episode_rows': episodes,
        'matrix_sha256': {f'matrices/evaluation/{arm}.json': sha(out/'matrices/evaluation'/(arm+'.json')) for arm in ARMS},
        'historical_revalidation': {'audit_sha256': sha(ROOT/m['source_audit']), 'physical_records': old['physical_attempts'],
            'model_records': old['model_attempts'], 'charged_as_new': False},
        'scope': 'complete frozen full-program-control execution/provenance/cost audit; comparison to monitor arms requires their separate final audit'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    try: result = audit(args.root.resolve())
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k != 'episode_rows'}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
