"""Reconstruct every independent-search request, native attempt and selection."""
import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new, verify_seal
from repro.adaptive_monitor.engine import application, physical_parity, NO_CUT
from repro.adaptive_monitor.proposal import validate_population
from repro.adaptive_monitor.evidence import risk_summary
from repro.monitor_factorial.learning import fitness
from repro.recovery_search.feedback_controls import MODES, plan_request, proposal_ids, ProposalViewTooLarge
from repro.recovery_search.search_design import discovery_design, RESAMPLING_ARM
from repro.recovery_search.search_execution_audit import audit as execution_audit
from scripts.run_monitor_factorial import NONE, FIXED, NOOP
from scripts.report_monitor_factorial import need
from scripts.report_adaptive_monitor_factorial import Audit as NativeSearchAudit
from scripts.report_recovery_ablation import paired
from scripts.run_recovery_independent_search import (REPETITIONS, PRIOR, SEARCH_RANDOM_SEEDS,
    implementation, verify_inputs, gate_record, unit_name, make_cases, budget_specs,
    baseline_plans, execution_config, feedback_record_paths)


def cost_summary(budget):
    attempts = budget['attempts']
    models = [a['receipt'] for a in attempts if a['claim']['kind'] == 'model_call']
    physical = [a['receipt'] for a in attempts if a['claim']['kind'] == 'rollout']
    need(all(a is not None for a in models+physical), 'unsettled cost')
    return {'native_attempts': len(physical), 'model_requests': len(models),
            'known_tokens': sum(a['costs']['tokens'] or 0 for a in models),
            'unknown_token_requests': sum(a['costs']['tokens'] is None for a in models),
            'model_request_wall_s': sum(a['costs']['wall_s'] for a in models),
            'physical_steps': sum(a['costs']['env_steps'] or 0 for a in physical),
            'state_queries': sum(a['costs']['public_state_queries'] or 0 for a in physical),
            'unknown_physical_cost_attempts': sum(any(a['costs'].get(k) is None for k in
                ('env_steps', 'public_state_queries', 'episode_wall_s_including_model_wait')) for a in physical),
            'episode_wall_s_including_model_wait': sum(a['costs']['episode_wall_s_including_model_wait'] or 0 for a in physical)}


def describe(values):
    return {'values': values, 'mean': statistics.mean(values),
            'sample_std': statistics.stdev(values) if len(values) > 1 else 0.,
            'min': min(values), 'max': max(values)}


def screening_analysis(cases, matrices, costs, source_tasks):
    comparisons, summaries, by_task = {}, {}, {}
    for name, rows in matrices.items():
        summaries[name] = {'cases': len(rows), 'valid': sum(r['valid'] for r in rows.values()),
                          'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values())}
        by_task[name] = {task: {'cases': sum(source_tasks[c['program']] == task for c in cases),
            'successes': sum(bool(rows[c['id']]['valid'] and rows[c['id']]['result']['success'])
                             for c in cases if source_tasks[c['program']] == task)} for task in sorted(set(source_tasks.values()))}
    for rep in range(REPETITIONS):
        for arm in MODES:
            name = unit_name(rep, arm)
            comparisons[name] = {base: paired(matrices[base], matrices[name]) for base in
                ('original', 'actions_only', 'actions_simple', 'historical_full',
                 unit_name(rep, 'matched_random'), unit_name(rep, RESAMPLING_ARM))}
    statistics_by_arm = {arm: {'successes': describe([summaries[unit_name(rep, arm)]['successes'] for rep in range(REPETITIONS)]),
        'discovery_cost': {key: describe([costs[unit_name(rep, arm)][key] for rep in range(REPETITIONS)])
                          for key in ('native_attempts', 'model_requests', 'known_tokens', 'physical_steps', 'state_queries')}}
        for arm in MODES}
    groups = {group: {name: {'cases': sum(c['condition_group'] == group for c in cases),
        'successes': sum(bool(rows[c['id']]['valid'] and rows[c['id']]['result']['success'])
                         for c in cases if c['condition_group'] == group)} for name, rows in matrices.items()}
        for group in sorted({c['condition_group'] for c in cases})}
    # Predeclared screening gate: only a repeatable useful search merits an
    # extension. This is not a hypothesis test or approval of a novel algorithm.
    clean_ids = [c['id'] for c in cases if c['condition_group'] == 'clean']
    withheld_tasks = {'NeedleReach', 'GauzeRetrieve', 'NeedleRegrasp'}
    gate = {}
    for arm in ('matched_random', 'matched_active'):
        checks = []
        for rep in range(REPETITIONS):
            name = unit_name(rep, arm)
            clean = paired({k: matrices['original'][k] for k in clean_ids}, {k: matrices[name][k] for k in clean_ids})
            transfer_gain = any(by_task[name][t]['successes'] > by_task['original'][t]['successes'] for t in withheld_tasks)
            cost = costs[name]
            checks.append({'repetition': rep,
                'valid_screening': summaries[name]['valid'] == len(cases),
                'beats_original': comparisons[name]['original']['net_success_difference'] > 0,
                'within_one_of_simple': comparisons[name]['actions_simple']['net_success_difference'] >= -1,
                'no_clean_regression': clean['invalid_pairs'] == 0 and clean['regressions'] == 0,
                'withheld_family_gain': transfer_gain,
                'known_discovery_cost': cost['unknown_token_requests'] == cost['unknown_physical_cost_attempts'] == 0})
        spread = statistics_by_arm[arm]['successes']['max'] - statistics_by_arm[arm]['successes']['min']
        gate[arm] = {'per_repetition': checks, 'success_count_spread': spread,
                     'screening_gate_passed': spread <= 3 and all(all(v for k, v in check.items() if k != 'repetition') for check in checks)}
    return {'summaries': summaries, 'paired_comparisons': comparisons, 'by_condition': groups,
            'by_task': by_task, 'statistics_by_arm': statistics_by_arm, 'ten_search_screening_gate': gate,
            'interpretation': 'Three repetitions are a screening cohort; no significance or final benchmark claim. Mismatched repetitions share donor evidence.'}


class SearchAudit(NativeSearchAudit):
    def __init__(self, out):
        self.out, self.base = out, verify_inputs(out)
        self.m = self.base
        self.prefix = False
        self.terminal = read(out/'results.json')
        need(self.terminal['status'] == 'finished' and self.terminal['manifest_sha256'] == self.m['sha256'], 'complete search terminal required')
        need(read(out/'admission.json') == gate_record(self.m), 'admission differs')
        need(self.terminal['admission_sha256'] == sha(out/'admission.json'), 'terminal admission differs')
        parents = {pid: read(out/'parents'/f'{pid}.json') for pid in range(13)}
        prior = ROOT/PRIOR
        for pid, parent in parents.items(): need(parent == read(prior/'parents'/f'{pid}.json'), 'source program differs')
        need(self.m['cases'] == make_cases(parents), 'scene split differs')
        design = discovery_design(REPETITIONS)
        need(read(out/'discovery-design.json') == design and self.m['schedule'] == design['schedule'], 'proposal schedule differs')
        need(self.m['search_random_seeds'] == list(SEARCH_RANDOM_SEEDS), 'acquisition seed differs')
        self.splits = {s: [c for c in self.m['cases'] if c['split'] == s] for s in ('development', 'screening')}
        seed_path, winner_path = prior/'seed-candidate.json', prior/'evaluation-plan.json'
        baselines = baseline_plans(read(seed_path), {'path': seed_path.relative_to(ROOT).as_posix(), 'sha256': sha(seed_path)},
            read(winner_path)['random_search']['candidate'], {'path': winner_path.relative_to(ROOT).as_posix(), 'sha256': sha(winner_path)})
        need(read(out/'baselines.json') == baselines, 'baseline construction differs')
        need(self.m['budget_specs'] == budget_specs(design, len(self.splits['screening']), len(baselines)), 'budget ceilings differ')
        self.execution = execution_audit(out, implementation())
        need(set(self.execution['budgets']) == set(self.m['budget_specs']) and self.execution['pending_at_start'] == 0, 'budget coverage incomplete')
        need(self.terminal['budgets'] == self.execution['budgets'], 'terminal cost differs')
        self.verified = {e['path']: e for e in self.execution['episode_rows']}
        self.models = {r['path']: r for r in self.execution['model_results']}
        self.jobs, self.apps, self.matrices, self.episodes = set(), set(), set(), set()
        self.online_models, self.proposals, self.records, self.auxiliary = set(), set(), [], set()
        self.accounted = set()
        self.current_budget = None
        self.prepared_baselines = baselines
        self.source_tasks = {pid: parent['task'] for pid, parent in parents.items() if pid >= 3}

    def use_budget(self, name, repetition=None):
        self.current_budget = name
        self.m = execution_config(self.base, name, repetition)

    def episode(self, c, label, program, policy):
        rel = f'{label}/{c["id"]}'
        need(self.verified[rel]['budget'] == self.current_budget, 'physical attempt charged to wrong search')
        row = super().episode(c, label, program, policy)
        for p in (self.out/rel/'allocation/models').glob('*/result.json'):
            need(self.models[p.parent.relative_to(self.out).as_posix()]['budget'] == self.current_budget,
                 'online inference charged to wrong search')
        return row

    def resample(self, pid, candidate, ref, original):
        base, dev = 'development/'+pid, self.splits['development']
        control = self.matrix(dev, base+'/none', candidate, NONE, ref)
        unsplit = self.matrix(dev, base+'/unsplit', {**candidate, 'layout': NO_CUT}, NONE, ref)
        parity = physical_parity(self.out, control, unsplit)
        self.expect('learning/'+pid+'/parity.json', {'valid': parity})
        record = {'status': 'invalid_layout_parity', 'candidate': candidate, 'pid': pid, 'ref': ref}
        if parity:
            fixed = self.matrix(dev, base+'/fixed', candidate, FIXED, ref)
            record.update(status='valid_candidate', none=control, fixed=fixed,
                          fixed_score=fitness(fixed, original), fixed_risk=risk_summary(self.out, fixed))
        self.expect('learning/'+pid+'/record.json', record)
        self.records.append({'pid': pid, 'status': record['status']})
        return record

    def proposal_step(self, step, submissions):
        out = self.out
        rep, arm, rnd = step['repetition'], step['arm'], step['round']
        unit = unit_name(rep, arm)
        base = f'search/{unit}/round{rnd}'
        paths = feedback_record_paths(out, step)
        try:
            planned = plan_request(read(out/'training-context.json'), read(out/'seed-candidate.json'), submissions,
                mode=arm, proposal_round=rnd, repetition=rep, repetitions=REPETITIONS,
                evidence_root=out if paths is not None else None, record_paths=paths)
        except ProposalViewTooLarge:
            self.expect(base+'/planning-failure.json', {'error_type': 'ProposalViewTooLarge', 'model_attempts': 0})
            need(not (out/base/'proposal').exists(), 'oversized request reached inference')
            return [], None, 'planning_error'
        need(not (out/base/'planning-failure.json').exists(), 'unexpected planning failure')
        for filename, value in [('view.json', planned['view']), ('host.json', planned['host']), ('sizing.json', planned['sizing_attempts'])]:
            self.expect(base+'/'+filename, value)
        if planned['packet'] is not None: self.expect(base+'/feedback-packet.json', planned['packet'])
        else: need(not (out/base/'feedback-packet.json').exists(), 'outcome-free arm retained feedback')
        need((out/base/'request.planned.json').read_bytes() == (out/base/'proposal/request.body.json').read_bytes() == planned['request'], 'actual request differs')
        key = base+'/proposal'
        need(key in self.models and key not in self.proposals and self.models[key]['budget'] == unit, 'proposal budget or coverage differs')
        self.proposals.add(key)
        self.accounted.add(read(out/key/'claim.json')['sha256'])
        result = read(out/key/'result.json')
        if result['status'] != 'valid_proposal': return [], None, result['status']
        value = validate_population(read(out/key/'submission.json'), used_ids=proposal_ids(read(out/'seed-candidate.json'), submissions, rnd))
        submissions.append({'round': rnd, 'submission': value})
        ref = {'path': (out/key/'submission.json').relative_to(ROOT).as_posix(), 'sha256': sha(out/key/'submission.json')}
        return value['candidates'], ref, result['status']

    def run(self):
        out, dev = self.out, self.splits['development']
        self.use_budget('shared')
        original = self.matrix(dev, 'parity/original', None, None, None)
        maximal = self.matrix(dev, 'parity/maximal', {'pair': NOOP, 'layout': {
            'priority_expression': 'move + grip + observe + both', 'max_new_boundaries': 12}},
            NONE, {'kind': 'maximal_layout_parity'})
        need(physical_parity(out, original, maximal), 'maximal layout changes physical behavior')
        self.expect('parity.json', {'valid': True, 'episodes': 18})
        common = self.acquire('seed', read(out/'seed-candidate.json'), self.m['prior_ref'], original, 'seed')
        records = {unit_name(rep, arm): {'seed': common} for rep in range(REPETITIONS) for arm in MODES}
        submissions = {name: [] for name in records}
        proposal_status = {}
        for step in self.base['schedule']:
            rep, arm, rnd = step['repetition'], step['arm'], step['round']
            unit = unit_name(rep, arm)
            self.use_budget(unit, rep)
            candidates, ref, status = self.proposal_step(step, submissions[unit])
            paths = []
            for candidate in candidates:
                pid = unit+'/'+candidate['pair']['id']
                record = (self.resample(pid, candidate, ref, original) if arm == RESAMPLING_ARM else
                          self.acquire(pid, candidate, ref, original, 'A' if arm == 'matched_active' else 'random_search'))
                records[unit][candidate['pair']['id']] = record
                paths.append(f'learning/{pid}/record.json')
            self.expect(f'search/{unit}/round{rnd}/completed.json', {'status': 'finished', 'proposal_status': status, 'record_paths': paths})
            proposal_status[f'{unit}/round{rnd}'] = status
        plans = dict(self.prepared_baselines)
        original_risk = risk_summary(out, original)
        for unit, candidates in records.items():
            selected = self.selection(unit, candidates, original, original_risk)
            plans[unit] = {'candidate': selected['candidate'], 'ref': selected['ref'],
                           'policy': FIXED if selected['candidate'] is not None else None}
        screening_plan = verify_seal(read(out/'screening-plan.json'))
        need(screening_plan['manifest_sha256'] == self.base['sha256'] and screening_plan['plans'] == plans, 'frozen selections differ')
        need(screening_plan['selection_sha256'] == {u: sha(out/'search'/u/'selection.json') for u in records}, 'selection bindings differ')
        need(self.terminal['screening_plan_sha256'] == sha(out/'screening-plan.json'), 'terminal selection differs')
        self.use_budget('screening')
        matrices = {}
        for name, plan in plans.items():
            rows = matrices[name] = self.matrix(self.splits['screening'], 'screening/'+name,
                plan['candidate'], plan['policy'], plan['ref'])
            h = sha(out/'matrices/screening'/(name+'.json'))
            need(self.terminal['matrix_sha256'][name] == h, 'terminal screening matrix differs')
            self.expect('checkpoints/screening/'+name+'.json', {'name': name, 'cases': len(rows),
                'valid': sum(r['valid'] for r in rows.values()),
                'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()), 'matrix_sha256': h})
        need(set(self.terminal['matrix_sha256']) == set(plans), 'screening coverage differs')
        need(set(self.verified) == self.episodes, 'unaccounted native attempt')
        need(set(self.models) == self.online_models | self.proposals, 'unaccounted model request')
        need(set(out.rglob('*-job.json')) == self.jobs, 'extra native jobs')
        need({p.parent.relative_to(out).as_posix() for p in out.rglob('claim.json')} == set(self.models), 'extra model request records')
        need(set((out/'budgets').rglob('budget.json')) == {out/'budgets'/name/'budget.json' for name in self.base['budget_specs']}, 'extra budget owners')
        need(set(out.joinpath('applications').rglob('*.json')) == self.apps, 'extra compiled applications')
        need(set(out.joinpath('matrices').rglob('*.json')) == self.matrices, 'extra native matrices')
        all_claims = {a['claim']['sha256'] for b in self.execution['budgets'].values() for a in b['attempts']}
        need(self.accounted == all_claims, 'unaccounted budget claim')
        costs = {name: cost_summary(budget) for name, budget in self.execution['budgets'].items()}
        analysis = screening_analysis(self.splits['screening'], matrices, costs, self.source_tasks)
        complete_valid = (self.execution['invalid_executions'] == 0 and self.execution['unknown_token_attempts'] == 0
                          and all(c['unknown_physical_cost_attempts'] == 0 for c in costs.values()))
        return {'schema': 'recovery-independent-search-audit-v1', 'audit_valid': True, 'complete_valid': complete_valid,
            'manifest_sha256': self.base['sha256'], 'terminal_sha256': sha(out/'results.json'),
            'auditor_sha256': sha(__file__), 'physical_attempts': len(self.episodes), 'model_attempts': len(self.models),
            'costs': costs, 'proposal_status': proposal_status, 'analysis': analysis,
            'ten_search_expansion_eligible': complete_valid and any(g['screening_gate_passed'] for g in analysis['ten_search_screening_gate'].values()),
            'execution_audit': {k: v for k, v in self.execution.items() if k not in ('episode_rows', 'model_results', 'budgets')},
            'scope': 'complete search and disjoint screening audit; final benchmark, joint synthesis/applicability and second environment remain separate'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try: result = SearchAudit(args.root.resolve()).run()
    except Exception as exc:
        result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: result[k] for k in ('audit_valid', 'complete_valid', 'physical_attempts', 'model_attempts', 'ten_search_expansion_eligible', 'message') if k in result}))
    return 0 if result.get('complete_valid') else 2


if __name__ == '__main__': raise SystemExit(main())
