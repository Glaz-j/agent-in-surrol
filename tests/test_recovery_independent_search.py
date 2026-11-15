import copy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read, write_new, sha
from repro.program_learning.budget import BudgetLedger
from repro.recovery_search.search_design import discovery_design
from repro.recovery_search.feedback_controls import MODES
from repro.recovery_search.engine import execute_one
from scripts.run_monitor_runtime_preflight import FIELDS
from scripts.run_recovery_independent_search import (make_cases, budget_specs, execution_config,
    resample_candidate, feedback_record_paths, gate_record, unit_name, REPETITIONS, SEARCH_RANDOM_SEEDS, run)
from repro.recovery_search.feedback_controls import ProposalViewTooLarge
from repro.monitor_factorial.learning import fitness
from scripts.report_recovery_independent_search import cost_summary, screening_analysis


class IndependentSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
        cls.parents = {i: read(prior/'parents'/f'{i}.json') for i in range(13)}
        cls.cases = make_cases(cls.parents)
        cls.screening = [c for c in cls.cases if c['split'] == 'screening']
        cls.seed = read(prior/'seed-candidate.json')

    def test_disjoint_scenes_and_programs_with_all_ten_screening_tasks(self):
        dev = [c for c in self.cases if c['split'] == 'development']
        self.assertEqual(len(dev), 9)
        self.assertEqual(len(self.screening), 66)
        self.assertFalse({c['seed'] for c in dev} & {c['seed'] for c in self.screening})
        self.assertFalse({c['program'] for c in dev} & {c['program'] for c in self.screening})
        self.assertEqual(len({self.parents[c['program']]['task'] for c in self.screening}), 10)
        self.assertEqual(sum(c['condition_group'] == 'clean' for c in self.screening), 30)
        for condition in ('strong', 'novel'):
            self.assertEqual(sum(c['condition_group'] == condition for c in self.screening), 18)
        self.assertEqual(len({c['id'] for c in self.cases}), len(self.cases))

    def test_each_search_has_its_own_equal_cap_and_screening_has_zero_models(self):
        specs = budget_specs(discovery_design(), len(self.screening), 5)
        self.assertEqual(len(specs), 20)
        self.assertEqual(len({v['owner'] for v in specs.values()}), len(specs))
        for rep in range(REPETITIONS):
            for arm in MODES:
                self.assertEqual(specs[unit_name(rep, arm)]['limits'], {'rollout': 660, 'model_call': 14})
        self.assertEqual(specs['screening']['limits'], {'rollout': 1518, 'model_call': 0})
        self.assertEqual(sum(s['limits']['rollout'] for s in specs.values()), 13500)
        self.assertEqual(sum(s['limits']['model_call'] for s in specs.values()), 264)

    def test_repetition_randomness_is_shared_across_arms_but_not_repetitions(self):
        manifest = {'sha256': 'unchanged', 'budget_specs': budget_specs(discovery_design(), 66, 5),
                    'search_random_seeds': list(SEARCH_RANDOM_SEEDS)}
        for rep in range(REPETITIONS):
            seeds = {execution_config(manifest, unit_name(rep, arm), rep)['random_seed'] for arm in MODES}
            self.assertEqual(seeds, {SEARCH_RANDOM_SEEDS[rep]})
        self.assertEqual(len(set(SEARCH_RANDOM_SEEDS)), REPETITIONS)
        self.assertNotIn('limits', manifest)

    def test_native_worker_uses_the_reserved_subledger_and_failed_attempt_stays_charged(self):
        with TemporaryDirectory(prefix='test-search-budget-', dir=ROOT/'runs') as tmp:
            out = Path(tmp)
            ledger = BudgetLedger(out/'budgets/r0/test', {'rollout': 1, 'model_call': 0}, owner='fixture', create=True)
            m = {'limits': ledger.config['limits'], 'budget_owner': 'fixture', 'sha256': 'manifest',
                 'implementation': {}, 'model_timeout_s': 75, 'watchdog_s': 180}
            case = next(c for c in self.cases if c['split'] == 'development')
            with patch('repro.recovery_search.engine.run_process', return_value={'exit_code': 1, 'timed_out': False}) as worker:
                row = execute_one(out, m, case, 'development/fixture', self.parents[case['program']], None, ledger)
            self.assertFalse(row['valid'])
            self.assertEqual(worker.call_count, 1)
            job = read(out/'development/fixture'/(case['id']+'-job.json'))
            self.assertEqual(job['budget_path'], ledger.root.relative_to(ROOT).as_posix())
            self.assertEqual(job['budget_owner'], ledger.config['owner'])
            summary = ledger.summary()
            self.assertEqual(summary['consumed'], {'rollout': 1, 'model_call': 0})
            self.assertEqual(summary['unsettled'], 0)
            self.assertEqual(summary['attempts'][0]['receipt']['status'], 'runtime_error')

    def test_wrong_worker_budget_is_rejected_before_consuming_a_slot(self):
        with TemporaryDirectory() as tmp:
            ledger = BudgetLedger(Path(tmp)/'budget', {'rollout': 1, 'model_call': 0}, owner='one', create=True)
            with self.assertRaisesRegex(ValueError, 'configuration differs'):
                execute_one(Path(tmp), {'limits': ledger.config['limits'], 'budget_owner': 'two'}, {}, '', {}, None, ledger)
            self.assertEqual(ledger.summary()['consumed']['rollout'], 0)

    def test_resampling_pays_only_three_matrices_and_rejects_invalid_parity(self):
        for parity, count in ((True, 3), (False, 2)):
            with self.subTest(parity=parity), TemporaryDirectory() as tmp, \
                 patch('scripts.run_recovery_independent_search.matrix', return_value={'fixture': {}}) as matrix, \
                 patch('scripts.run_recovery_independent_search.physical_parity', return_value=parity), \
                 patch('scripts.run_recovery_independent_search.fitness', return_value={'eligible': True}), \
                 patch('scripts.run_recovery_independent_search.risk_summary', return_value={'unknown': 0}):
                record = resample_candidate(Path(tmp), {}, [], 'r0/resample/candidate', self.seed, {}, object(), {})
                self.assertEqual(matrix.call_count, count)
                self.assertEqual(record['status'], 'valid_candidate' if parity else 'invalid_layout_parity')
                self.assertTrue(all(call.args[5]['max_model_calls'] == 0 for call in matrix.call_args_list))

    def test_mismatched_feedback_requires_completed_donor_round(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            step = {'arm': 'mismatched_random', 'round': 1, 'feedback_repetition': 1}
            path = root/'search/r1/matched_random/round0/completed.json'
            write_new(path, {'status': 'finished', 'record_paths': ['learning/donor/record.json']})
            self.assertEqual(feedback_record_paths(root, step), ['learning/donor/record.json'])
            step['feedback_repetition'] = 2
            with self.assertRaises(FileNotFoundError): feedback_record_paths(root, step)
            step = {'arm': 'no_feedback', 'round': 1}
            self.assertIsNone(feedback_record_paths(root, step))

    def test_invalid_bank_does_not_admit_expensive_searches(self):
        manifest = {'sha256': 'test', 'bank_gate_audit': 'fixture'}
        with patch('scripts.run_recovery_independent_search.historical_gate', return_value={'valid': True}), \
             patch('scripts.run_recovery_independent_search.read', return_value={'schema': 'recovery-fixed-pool-audit-v1', 'audit_valid': True, 'complete_valid': False}):
            with self.assertRaisesRegex(ValueError, 'complete valid'): gate_record(manifest)

    def synthetic_screening(self):
        names = ['original', 'seed_fixed', 'historical_full', 'actions_only', 'actions_simple']
        names += [unit_name(rep, arm) for rep in range(REPETITIONS) for arm in MODES]
        matrices = {name: {c['id']: {'valid': True, 'result': {**{k: c['id'] for k in FIELDS},
            'success': 'matched_random' in name or 'matched_active' in name}} for c in self.screening} for name in names}
        costs = {unit_name(rep, arm): {'native_attempts': 100, 'model_requests': 4, 'known_tokens': 1000,
            'physical_steps': 200, 'state_queries': 30, 'unknown_token_requests': 0,
            'unknown_physical_cost_attempts': 0} for rep in range(REPETITIONS) for arm in MODES}
        return matrices, costs, {pid: p['task'] for pid, p in self.parents.items() if pid >= 3}

    def test_screening_reports_worst_repetition_and_rejects_large_variation(self):
        matrices, costs, tasks = self.synthetic_screening()
        baseline = screening_analysis(self.screening, matrices, costs, tasks)
        self.assertTrue(baseline['ten_search_screening_gate']['matched_random']['screening_gate_passed'])
        for c in self.screening[:4]: matrices['r1/matched_random'][c['id']]['result']['success'] = False
        result = screening_analysis(self.screening, matrices, costs, tasks)
        self.assertFalse(result['ten_search_screening_gate']['matched_random']['screening_gate_passed'])
        self.assertEqual(result['statistics_by_arm']['matched_random']['successes']['values'], [66, 62, 66])
        self.assertEqual(result['statistics_by_arm']['matched_random']['successes']['min'], 62)

    def test_unknown_cost_prevents_screening_gate_even_with_perfect_scores(self):
        matrices, costs, tasks = self.synthetic_screening()
        costs['r2/matched_random']['unknown_token_requests'] = 1
        result = screening_analysis(self.screening, matrices, costs, tasks)
        self.assertFalse(result['ten_search_screening_gate']['matched_random']['screening_gate_passed'])

    def test_pending_and_unknown_costs_are_not_reported_as_free(self):
        with self.assertRaisesRegex(ValueError, 'unsettled'):
            cost_summary({'attempts': [{'claim': {'kind': 'model_call'}, 'receipt': None}]})
        cost = cost_summary({'attempts': [{'claim': {'kind': 'model_call'}, 'receipt': {
            'costs': {'tokens': None, 'wall_s': 2}}}]})
        self.assertEqual(cost['known_tokens'], 0)
        self.assertEqual(cost['unknown_token_requests'], 1)

    def test_synthetic_full_dispatch_keeps_failed_rounds_and_freezes_all_winners_before_screening(self):
        # Orchestration fixture only: no simulator or HTTP transport is started.
        # Synthetic ledgers/artifacts live in a temporary directory and are never
        # admitted or reported as research observations.
        from contextlib import ExitStack
        import scripts.run_recovery_independent_search as runner
        design = discovery_design()
        valid = read(ROOT/'runs/adaptive-monitor-factorial-v1-20261112/search/random_search/round0/proposal/submission.json')
        with TemporaryDirectory(prefix='test-search-dispatch-', dir=ROOT/'runs') as tmp:
            root = Path(tmp)
            manifest = {'sha256': 'synthetic_fixture', 'cases': self.cases, 'schedule': design['schedule'],
                'budget_specs': budget_specs(design, 66, 5), 'search_random_seeds': list(SEARCH_RANDOM_SEEDS),
                'prior_ref': {}, 'proposal_timeout_s': 300}
            write_new(root/'admission.json', {'synthetic_fixture': True})
            write_new(root/'seed-candidate.json', self.seed)
            write_new(root/'training-context.json', {'synthetic_fixture': True})
            write_new(root/'baselines.json', {name: {'candidate': None, 'policy': None, 'ref': None}
                for name in ('original', 'seed_fixed', 'historical_full', 'actions_only', 'actions_simple')})
            calls, screens = [], []
            risk = {'unknown': 0, 'silent_failures': 0}

            def synthetic_matrix(out, m, cases, label, candidate, policy, ledger, ref):
                if label.startswith('screening/'):
                    frozen = read(out/'screening-plan.json')
                    self.assertEqual(len(frozen['plans']), 23)
                    self.assertEqual(len(frozen['selection_sha256']), 18)
                    self.assertEqual(len(calls), 65)
                    self.assertEqual(ledger.config['limits']['model_call'], 0)
                    screens.append(label)
                rows = {c['id']: {'valid': True, 'result': {'success': True, 'env_steps': 1,
                    'public_state_queries': 0, 'model_tokens': 0}, 'model_wall_s': 0} for c in cases}
                write_new(out/'matrices'/(label+'.json'), rows)
                return rows

            def synthetic_acquire(out, m, dev, pid, candidate, ref, ledger, original, *, branch):
                rows = synthetic_matrix(out, m, dev, 'development/'+pid+'/fixed', candidate, None, ledger, ref)
                record = {'status': 'valid_candidate', 'candidate': candidate, 'pid': pid, 'ref': ref,
                          'fixed_score': fitness(rows, original), 'fixed_risk': risk}
                write_new(out/'learning'/pid/'record.json', record)
                return record

            def synthetic_plan(training, seed, submissions, **kwargs):
                if kwargs['mode'] == 'matched_active' and kwargs['proposal_round'] == 0 and kwargs['repetition'] == 0:
                    raise ProposalViewTooLarge('synthetic oversized prompt')
                raw = json.dumps({'mode': kwargs['mode'], 'round': kwargs['proposal_round'],
                                  'rep': kwargs['repetition'], 'ids': [s['round'] for s in submissions]}).encode()
                return {'request': raw, 'view': {'synthetic_fixture': True}, 'host': {}, 'sizing_attempts': [], 'packet': None}

            def synthetic_propose(raw, tool, dest, ledger, validator, **kwargs):
                calls.append(json.loads(raw))
                claim = ledger.claim('model_call', hashlib.sha256(raw).hexdigest())
                status = 'provider_error' if len(calls) == 1 else 'valid_proposal'
                if status == 'valid_proposal':
                    value = copy.deepcopy(valid)
                    for i, candidate in enumerate(value['candidates']): candidate['pair']['id'] = f'fixture_{len(calls)}_{i}'
                    write_new(dest/'submission.json', validator(value))
                record = {'status': status, 'synthetic_fixture': True}
                write_new(dest/'result.json', record)
                ledger.settle(claim, status='completed' if status == 'valid_proposal' else status,
                              evidence_sha256=sha(dest/'result.json'), costs={'tokens': 20, 'wall_s': 0, 'http_attempts': 1})
                return record

            real_read_text = Path.read_text
            def fixture_read_text(path, *args, **kwargs):
                return 'synthetic-token' if path.name == 'bridge-token' else real_read_text(path, *args, **kwargs)
            with ExitStack() as stack:
                for name, value in {'verify_inputs': lambda out: manifest, 'gate_record': lambda m: {'synthetic_fixture': True},
                    'published': lambda *args: None, 'matrix': synthetic_matrix, 'acquire': synthetic_acquire,
                    'physical_parity': lambda *args: True, 'risk_summary': lambda *args: risk,
                    'plan_request': synthetic_plan, 'propose': synthetic_propose}.items():
                    stack.enter_context(patch.object(runner, name, value))
                stack.enter_context(patch.object(Path, 'read_text', fixture_read_text))
                stack.enter_context(patch('builtins.print'))
                run(root)
            result = read(root/'results.json')
            self.assertEqual(result['status'], 'finished')
            self.assertEqual(len(screens), 23)
            self.assertEqual(sum(b['consumed']['model_call'] for b in result['budgets'].values()), 65)
            self.assertEqual(read(root/'search/r0/matched_random/round0/completed.json')['proposal_status'], 'provider_error')
            self.assertEqual(read(root/'search/r0/matched_active/round0/completed.json')['proposal_status'], 'planning_error')


if __name__ == '__main__': unittest.main()
