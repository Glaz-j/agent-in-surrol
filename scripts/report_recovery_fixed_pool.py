"""Audit the paid common bank and replay acquisition with hidden future labels."""
import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha
from repro.program_learning.budget import BudgetLedger
from repro.adaptive_monitor.engine import application
from repro.adaptive_monitor.evidence import observed_alarms, pair_value
from repro.recovery_search.fixed_pool import program_pool, condition_pool, replay, REPLAY_SEEDS
from repro.recovery_search.execution_audit import audit as execution_audit
from scripts.run_recovery_fixed_pool import (verify_inputs, implementation, make_cases, make_plans,
                                            gate_record, PRIOR, POOL_SIZE)
from scripts.report_recovery_ablation import verify_row, summarize
from scripts.report_monitor_factorial import need, pair_check


def acquisition_analysis(designs, observations, horizons, rounds):
    replays, totals = {}, {}
    modes = [('adaptive', REPLAY_SEEDS[0])] + [('random', seed) for seed in REPLAY_SEEDS]
    for mode, seed in modes:
        label = mode if mode == 'adaptive' else f'random_{seed}'
        group = replays[label] = {}
        total = {'new_known_score': 0., 'new_invalid_labels': 0,
                 'revealed_known_resource_score': 0., 'revealed_unknown_cost_pairs': 0,
                 'revealed_pairs': 0, 'new_silent_failures': 0, 'new_harmful_interventions': 0}
        for candidate, by_program in observations.items():
            group[candidate] = {}
            for pid, labels in by_program.items():
                # Only the helper's reveal() function exposes a selected observation.
                r = replay(designs[pid], labels, mode=mode, random_seed=seed+100*int(pid),
                           horizon=horizons[pid], rounds=rounds)
                group[candidate][pid] = r
                for k in ('new_known_score', 'new_invalid_labels', 'revealed_known_resource_score',
                          'revealed_unknown_cost_pairs', 'revealed_pairs'):
                    total[k] += r[k]
                for h in r['revealed_history'][len(designs[pid]['warm_ids']):]:
                    if h['valid']:
                        total['new_silent_failures'] += h.get('silent_failure') is True
                        total['new_harmful_interventions'] += h.get('harmful_intervention') is True
        totals[label] = total
    random_scores = [totals[f'random_{s}']['new_known_score'] for s in REPLAY_SEEDS]
    return {'replays': replays, 'totals': totals,
        'random_score_summary': {'mean': statistics.mean(random_scores),
            'sample_std': statistics.stdev(random_scores), 'minimum': min(random_scores),
            'maximum': max(random_scores), 'replays': len(random_scores),
            'scope': 'three correlated offline acquisition replays on one shared bank, not three independent model searches'}}


def audit(out):
    m = verify_inputs(out)
    need(m['schema'] == 'recovery-fixed-pool-v1', 'bank schema differs')
    candidates = program_pool(ROOT/PRIOR, ROOT)
    need(read(out/'candidates.json') == candidates, 'outcome-independent candidate inventory differs')
    designs = {str(pid): condition_pool(read(ROOT/PRIOR/'pools'/f'{pid}.json'), POOL_SIZE) for pid in range(3)}
    need(read(out/'designs.json') == designs, 'design coverage selection differs')
    cases, plans = make_cases(designs), make_plans(candidates)
    need(m['cases'] == cases and m['arms'] == list(plans) and read(out/'plans.json') == plans,
         'bank cases or policy arms differ')
    need(m['replay_seeds'] == list(REPLAY_SEEDS) and m['acquisition_rounds'] == 3, 'query protocol differs')
    need(read(out/'admission.json') == gate_record(m), 'historical gate differs')
    attempts = len(cases)*len(plans)
    need(m['limits'] == {'rollout': attempts, 'model_call': 0}, 'bank attempt ceiling differs')
    execution = execution_audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget['unsettled'] == 0 and budget['consumed'] == m['limits'], 'bank is incomplete')
    terminal = read(out/'results.json')
    need(terminal['status'] == 'finished' and terminal['manifest_sha256'] == m['sha256'], 'bank terminal state differs')
    need(terminal['budget'] == budget and terminal['admission_sha256'] == sha(out/'admission.json'), 'bank cost or admission drift')
    need(set(terminal['matrix_sha256']) == set(plans), 'bank matrix coverage differs')
    episodes = {e['path']: e for e in execution['episode_rows']}
    expected = {f'evaluation/{arm}/{c["id"]}' for arm in plans for c in cases}
    need(set(episodes) == expected and len(episodes) == execution['physical_attempts_verified'] == attempts,
         'native bank coverage differs')
    need(len(list(out.rglob('*-job.json'))) == attempts, 'extra bank job')
    matrices, summaries = {}, {}
    for arm, plan in plans.items():
        mp = out/'matrices/evaluation'/f'{arm}.json'
        need(sha(mp) == terminal['matrix_sha256'][arm], 'bank matrix binding differs')
        rows = matrices[arm] = read(mp)
        need(set(rows) == {c['id'] for c in cases}, 'bank matrix cases differ')
        candidate = candidates[plan['candidate_index']]
        programs = {}
        for pid in range(3):
            app = application(read(out/'parents'/f'{pid}.json'), candidate['candidate'], candidate['ref'])
            need(app == read(out/'prepared-applications'/f'c{plan["candidate_index"]}'/f'{pid}.json')
                 == read(out/'applications/evaluation'/arm/f'{pid}.json'), 'bank program compilation differs')
            programs[pid] = app['program']
        for c in cases:
            verify_row(out, arm, c, rows[c['id']], programs[c['program']], plan['policy'],
                       episodes[f'evaluation/{arm}/{c["id"]}'])
        summaries[arm] = summarize(out, rows)
    observations = {}
    label_quality = {'valid': 0, 'invalid': 0, 'reasons': {}}
    for i, candidate in enumerate(candidates):
        by_program = observations[f'c{i}'] = {str(pid): {} for pid in range(3)}
        for c in cases:
            a, b = matrices[f'c{i}_none'][c['id']], matrices[f'c{i}_fixed'][c['id']]
            if a['valid'] and b['valid']: pair_check(a['result'], b['result'])
            evidence = observed_alarms((out/b['result_path']).parent) if b['valid'] else None
            value = pair_value(a, b, evidence)
            row = {'candidate': c['condition'], **value,
                   'control_result_path': a['result_path'], 'monitored_result_path': b['result_path']}
            by_program[str(c['program'])][c['condition']] = row
            label_quality['valid' if value['valid'] else 'invalid'] += 1
            if not value['valid']:
                reason = value['reason']
                label_quality['reasons'][reason] = label_quality['reasons'].get(reason, 0)+1
    horizons = {str(pid): read(out/'parents'/f'{pid}.json')['max_episode_steps'] for pid in range(3)}
    acquisitions = acquisition_analysis(designs, observations, horizons, m['acquisition_rounds'])
    costs = {'physical_attempts': attempts, 'model_attempts': 0,
             'physical_steps': sum(s['physical_steps'] for s in summaries.values()),
             'state_queries': sum(s['state_queries'] for s in summaries.values()),
             'unknown_cost_episodes': sum(s['unknown_cost_episodes'] for s in summaries.values()),
             'summed_episode_wall_s': sum(e['receipt']['costs'].get('episode_wall_s_including_model_wait') or 0
                                          for e in budget['attempts'])}
    return {'schema': 'recovery-fixed-pool-audit-v1', 'audit_valid': True,
            'complete_valid': execution['invalid_executions'] == 0, 'manifest_sha256': m['sha256'],
            'auditor_sha256': sha(__file__), 'terminal_sha256': sha(out/'results.json'),
            'paid_bank_costs': costs, 'summaries': summaries, 'label_quality': label_quality,
            'observations': observations, 'acquisition': acquisitions,
            'execution_audit': {k: v for k, v in execution.items() if k not in ('episode_rows', 'model_results')},
            'scope': m['scope'], 'interpretation': 'The score measures discovery of the historical counterexample '
                'heuristic under equal query-count ceilings, not held-out program success. Unknown labels remain '
                'explicit. Replay-exposed resource scores do not replace the cost of collecting the full bank.'}


def markdown(r):
    costs = r['paid_bank_costs']
    lines = ['# Common-bank acquisition diagnostic', '',
        f"Paid bank: {costs['physical_attempts']} native attempts, {costs['model_attempts']} model attempts, "
        f"{costs['physical_steps']} physical steps, {costs['state_queries']} state queries.", '',
        '| Replay | New known score | Invalid new labels | Exposed pairs | Known resource score |',
        '|---|---:|---:|---:|---:|']
    for name, v in r['acquisition']['totals'].items():
        lines.append(f"| {name} | {v['new_known_score']:.3f} | {v['new_invalid_labels']} | "
                     f"{v['revealed_pairs']} | {v['revealed_known_resource_score']:.3f} |")
    lines += ['', r['scope'], '', r['interpretation'], '',
              'These replays do not satisfy the planned three independent generation-search repetitions.', '']
    return '\n'.join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    try: result = audit(args.root.resolve())
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    if result['audit_valid']:
        with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as f: f.write(markdown(result))
    print(json.dumps({k: result[k] for k in ('audit_valid', 'complete_valid', 'paid_bank_costs', 'message') if k in result}))
    return 0 if result.get('complete_valid') else 2


if __name__ == '__main__': raise SystemExit(main())
