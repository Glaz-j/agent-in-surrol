"""Reconstruct native group search, paired learning, calibration and evaluation."""
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_skill_group_v5_snapshot import audit as execution_audit
from scripts.run_skill_group_factorial_v5 import BASE_STRUCTURE, ARMS, summarize, SEED_RESPONSE
from scripts.report_monitor_factorial import need
from scripts.audit_skill_group_reachable_learning import Audit as ReachableAudit
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.skill_group_reachable.proposal import validate_population, validate_required_structure, validate_candidate_prefix
from repro.skill_group_reachable.engine import application, control_parity
from repro.skill_group_learning_v3.evidence import group_events, select_points, paired_sample, structure_metrics, select_candidate
from repro.skill_factorial_reachable.search import catalog, feedback_view, rows_for, fixed_plan, ATOMIC, request_contract
from repro.skill_groups.routing import fit_router
from repro.monitor_factorial.learning import fitness
from repro.adaptive_monitor.scenarios import specification


class Audit:
    def __init__(self, out):
        self.out = out
        self.m = verify_seal(read(out/'manifest.json'))
        self.report = read(out/'results.json')
        need(self.report['status'] in ('finished', 'initial_proposal_rejected', 'initial_candidate_invalid'), 'terminal study required')
        self.execution = execution_audit(out)
        self.budget = BudgetLedger(out/'budget', self.m['limits'], owner=self.m['budget_owner']).summary()
        need(self.budget['unsettled'] == 0, 'terminal unsettled attempts')
        self.verified = {r['path']: r for r in self.execution['episode_rows']}
        self.episodes, self.models, self.jobs, self.apps, self.matrices, self.auxiliary, self.accounted = set(), set(), set(), set(), set(), set(), set()
        self.records = []
        self.splits = {s: [c for c in self.m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'evaluation')}

    def expect(self, path, value):
        need(read(self.out/path) == value, 'reconstruction differs: '+path)
        self.auxiliary.add(path)
        return value

    def episode(self, case, label, program):
        out, m = self.out, self.m
        dest = out/label/case['id']
        rel = dest.relative_to(out).as_posix()
        need(rel in self.verified and rel not in self.episodes, 'unverified or repeated physical execution: '+rel)
        self.episodes.add(rel)
        jp = dest.parent/(dest.name+'-job.json')
        self.jobs.add(jp)
        job = read(jp)
        self.accounted.add(job['claim']['sha256'])
        spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
        need(job['program'] == program and job['policy'] is None and job['scenario_parameters'] == case['parameters'], 'program/scenario differs')
        need(job['case'] == {'id': rel, 'seed': case['seed'], 'condition': spec['condition']}, 'case identity differs')
        need(job['model_timeout_s'] == m['model_timeout_s'], 'model deadline differs')
        result = read(dest/'result.json') if (dest/'result.json').exists() else None
        return {'result': result, 'valid': self.verified[rel]['valid'], 'receipt': read(dest/'receipt.json'),
                'model_wall_s': 0 if result and result['model_calls'] == 0 else None,
                'result_path': rel+'/result.json'}

    def matrix(self, cases, label, candidate, policy, ref):
        apps = {}
        for i in sorted({c['program'] for c in cases}):
            app = application(read(self.out/'parents'/f'{i}.json'), candidate, policy, ref)
            path = f'applications/{label}/{i}.json'
            self.expect(path, app)
            self.apps.add(self.out/path)
            apps[i] = app
        rows = {c['id']: self.episode(c, label, apps[c['program']]['program']) for c in cases}
        path = 'matrices/'+label+'.json'
        self.expect(path, rows)
        self.matrices.add(self.out/path)
        return rows, apps

    def acquire(self, cases, label, candidate, ref, original, *, fit):
        return ReachableAudit.acquire(self, cases, label, candidate, ref, original, fit=fit, selector='guard_feasible')

    def generate(self, original, records, branch, round_index, structure):
        out = self.out
        namespace, system, tool = request_contract(branch, round_index, structure)
        for examples, chars in ((3, 2400), (2, 1200), (1, 600)):
            view = feedback_view(out, self.splits['development'], records, original, branch=branch, round_index=round_index,
                                 fixed_structure=structure, examples=examples, chars=chars)
            raw = request_bytes([{'role': 'system', 'content': system}, {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], tool)
            if len(raw) <= 128000: break
        need(len(raw) <= 128000, 'proposal view too large')
        base = f'search/{branch}/round{round_index}'
        self.expect(base+'/view.json', view)
        need((out/base/'request.planned.json').read_bytes() == raw, 'planned proposal differs from development evidence')
        pd = out/base/'proposal'
        self.models.add(pd.relative_to(out).as_posix())
        self.accounted.add(read(pd/'claim.json')['sha256'])
        need((pd/'request.body.json').read_bytes() == raw, 'executed proposal differs')
        result = read(pd/'result.json')
        if result['status'] != 'valid_proposal': return [], None
        parents = {i: read(out/'parents'/f'{i}.json') for i in sorted({c['program'] for c in self.splits['development']})}
        value = read(pd/'submission.json')
        validate_required_structure(value, structure)
        validate_candidate_prefix(value, namespace)
        validate_population(value, parents, known_candidates=tuple(records), known_versions=catalog(records))
        if structure is not None: need(all(c['structure'] == structure for c in value['candidates']), 'fixed structure changed')
        return value['candidates'], {'study_manifest_sha256': self.m['sha256'],
            'path': (pd/'submission.json').relative_to(out).as_posix(), 'sha256': sha(pd/'submission.json')}

    def select(self, branch, records, original):
        rows = {'original': original}
        metrics = {'original': {'paired_improved_control_episodes': 0, 'interfaces_shared_across_programs': 0,
                                'probed_source_action_calls': 0, 'compressed_native_source_bytes': 0}}
        costs = {'original': 0}
        for key, record in records.items():
            value = rows_for(record, joint=branch != 'A')
            if value is not None: rows[key], metrics[key], costs[key] = value, record['metrics'], record['validation_resource_units']
        decision = select_candidate(rows, original, metrics, costs)
        self.expect('search/'+branch+'/selection.json', decision)
        need(decision['selected'] is not None, 'no valid selected program')
        return None if decision['selected'] == 'original' else records[decision['selected']]

    def calibrate(self, original, record, name):
        if record is None:
            self.expect(f'calibration/{name}/selection.json', {'selected': 'original', 'reason': 'development selected original'})
            return fixed_plan(None)
        refit = name == 'stack'
        model = fit_router(read(self.out/record['samples_path'])) if refit else record['model']
        self.expect(f'calibration/{name}/model.json', {'model': model, 'refit_after_A_selection': refit,
            'source_samples_sha256': sha(self.out/record['samples_path'])})
        plans = {'original': fixed_plan(None), 'fixed': fixed_plan(record)}
        for threshold in self.m['thresholds']:
            plans[str(threshold)] = {'candidate': record['candidate'], 'ref': record['ref'],
                                    'policy': {'kind': 'learned', 'models': model['models'], 'threshold': threshold}}
        rows = {'original': original}
        for key, plan in plans.items():
            if key != 'original': rows[key], _ = self.matrix(self.splits['calibration'], f'calibration/{name}/{key}',
                plan['candidate'], plan['policy'], plan['ref'])
        scores = {key: fitness(value, original) for key, value in rows.items()}
        reference_valid = scores['original']['eligible']
        eligible = [key for key, score in scores.items() if reference_valid and score['eligible'] and score['regressions'] == 0]
        selected = min(eligible, key=lambda key: (-scores[key]['successes'], -scores[key]['utility'], key)) if eligible else 'original'
        self.expect(f'calibration/{name}/selection.json', {'selected': selected, 'scores': scores, 'plan': plans[selected], 'reference_valid': reference_valid,
            'scope': 'independent scene calibration; no claim of population or physical safety guarantee'})
        return plans[selected]

    def finish(self, expected, complete):
        self.expect('results.json', expected)
        need(self.episodes == set(self.verified), 'unaccounted physical execution')
        need(self.models == {r['path'] for r in self.execution['model_results']}, 'unaccounted model request')
        need(self.accounted == {e['claim']['sha256'] for e in self.budget['attempts']}, 'unaccounted cost claim')
        need(self.jobs == set(self.out.rglob('*-job.json')), 'unaccounted jobs')
        need(self.apps == set((self.out/'applications').rglob('*.json')), 'unaccounted applications')
        need(self.matrices == set((self.out/'matrices').rglob('*.json')), 'unaccounted matrices')
        for directory in ('learning', 'calibration'):
            need(set((self.out/directory).rglob('*.json')) <= {self.out/p for p in self.auxiliary}, 'unaccounted '+directory+' artifact')
        return {'schema': 'skill-group-factorial-audit-v5', 'audit_valid': True, 'factorial_complete': complete,
            'manifest_sha256': self.m['sha256'], 'results_sha256': sha(self.out/'results.json'), 'auditor_sha256': sha(__file__),
            'execution_auditor_sha256': sha(ROOT/'scripts/audit_skill_group_v5_snapshot.py'), 'acquisition_auditor_sha256': sha(ROOT/'scripts/audit_skill_group_reachable_learning.py'), 'execution': self.execution,
            'learning_records': self.records, 'matrix_sha256': {p.relative_to(self.out).as_posix(): sha(p) for p in sorted(self.matrices)},
            'scope': 'native factorial execution, model feedback isolation, paired learning, selection and calibration; continual task orders remain separate'}

    def run(self):
        out, m, dev = self.out, self.m, self.splits['development']
        original, _ = self.matrix(dev, 'development/original', None, None, None)
        raw = read(ROOT/SEED_RESPONSE)
        population = json.loads(raw['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
        validate_population(population, {i: read(out/'parents'/f'{i}.json') for i in range(3)})
        ref = {'kind': 'shared_historical_candidate_after_development_diagnostic', 'path': SEED_RESPONSE,
               'sha256': sha(ROOT/SEED_RESPONSE), 'candidate_index': 0}
        self.expect('seed-candidate.json', {'candidate': population['candidates'][0], 'ref': ref})
        seed = self.acquire(dev, 'seed', population['candidates'][0], ref, original, fit=True)
        if seed['status'] != 'valid_candidate' or seed['best_fixed_version'] is None:
            return self.finish({'status': 'initial_candidate_invalid', 'manifest_sha256': m['sha256'], 'budget': self.budget}, False)
        atomic = copy.deepcopy(seed['candidate'])
        atomic.update(id='atomic_initial', parents=[], structure=ATOMIC,
            rationale='Predeclared atomic-boundary ablation with identical common version bodies and fresh physical evidence.')
        atomic_ref = {'kind': 'atomic_structure_ablation', 'source': ref, 'source_candidate': seed['candidate']['id']}
        atomic_seed = self.acquire(dev, 'atomic_seed', atomic, atomic_ref, original, fit=True)
        selected = {}
        for branch, structure, initial in (('A', None, seed), ('joint', None, seed), ('atomic', ATOMIC, atomic_seed), ('fixed', BASE_STRUCTURE, seed)):
            records = {initial['candidate']['id']: initial} if structure is None or initial['candidate']['structure'] == structure else {}
            for round_index in range(m['rounds']):
                candidates, ref = self.generate(original, records, branch, round_index, structure)
                for candidate in candidates:
                    records[candidate['id']] = self.acquire(dev, branch+'/'+candidate['id'], candidate, ref, original, fit=branch != 'A')
            selected[branch] = self.select(branch, records, original)
        calibration, _ = self.matrix(self.splits['calibration'], 'calibration/original', None, None, None)
        plans = {'original': fixed_plan(None), 'seed_fixed': fixed_plan(seed), 'A': fixed_plan(selected['A'])}
        for name, record in (('B', seed), ('stack', selected['A']), ('joint', selected['joint']), ('atomic', selected['atomic']), ('fixed', selected['fixed'])):
            plans[name] = self.calibrate(calibration, record, name)
        # Reconstruct the checkpoint from exactly the earlier paid attempts,
        # including rejected proposals and failed native executions.
        entries = [e for e in self.budget['attempts'] if e['claim']['sha256'] in self.accounted]
        checkpoint = {**self.budget, 'attempts': entries, 'unsettled': 0,
                      'consumed': {kind: sum(e['claim']['kind'] == kind for e in entries) for kind in m['limits']}}
        self.expect('evaluation-plan.json', seal({'plans': plans, 'budget_before_evaluation': checkpoint}))
        scores = {}
        for name in ARMS:
            plan = plans[name]
            rows, _ = self.matrix(self.splits['evaluation'], 'evaluation/'+name, plan['candidate'], plan['policy'], plan['ref'])
            scores[name] = summarize(rows, self.splits['evaluation'])
        expected = {'schema': 'skill-group-factorial-results-v1', 'status': 'finished', 'manifest_sha256': m['sha256'],
                    'scores': scores, 'budget': self.budget, 'evaluation_plan_sha256': sha(out/'evaluation-plan.json')}
        return self.finish(expected, True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try: result = Audit(args.root.resolve()).run()
    except Exception as exc: result = {'audit_valid': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('execution', 'learning_records', 'matrix_sha256')}), flush=True)
    return 0 if result['audit_valid'] else 2


if __name__ == '__main__': raise SystemExit(main())
