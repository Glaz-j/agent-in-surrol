import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read, seal, write_new
from repro.recovery_search.fixed_pool import condition_pool
from repro.recovery_search.execution_audit import audit as execution_audit
from scripts.run_recovery_fixed_pool import make_cases, make_plans, gate_record
from scripts.report_recovery_fixed_pool import acquisition_analysis


class FixedPoolProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
        cls.designs = {str(i): condition_pool(read(prior/'pools'/f'{i}.json')) for i in range(3)}

    def test_bank_budget_covers_every_program_condition_policy_pair(self):
        cases = make_cases(self.designs)
        plans = make_plans([None]*9)
        self.assertEqual(len(cases)*len(plans), 648)
        self.assertEqual(len({(c['program'], c['seed'], c['condition']) for c in cases}), 36)
        self.assertEqual({c['seed'] for c in cases}, {1703})
        for pid in range(3):
            self.assertEqual(sum(c['program'] == pid for c in cases), 12)
        for i in range(9):
            self.assertEqual(plans[f'c{i}_none']['candidate_index'], plans[f'c{i}_fixed']['candidate_index'])
            self.assertEqual(plans[f'c{i}_none']['policy']['max_model_calls'], 0)
            self.assertEqual(plans[f'c{i}_fixed']['policy']['max_model_calls'], 0)

    def test_native_auditor_rejects_the_wrong_implementation_before_accepting_evidence(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_new(root/'manifest.json', seal({'implementation': {'native': 'one'}}))
            with self.assertRaisesRegex(ValueError, 'implementation drift'):
                execution_audit(root, {'native': 'two'})

    def test_admission_requires_complete_physical_reproduction(self):
        good = {'audit_valid': True, 'complete_valid': True, 'instrumentation_physical_parity': True,
                'historical_reproduction': {'original': {'exact_physical_parity': True},
                                            'full': {'exact_physical_parity': True}},
                'summaries': {'original': {'successes': 160}, 'full': {'successes': 210}},
                'manifest_sha256': 'historical'}
        manifest = {'historical_gate_audit': 'unused-fixture.json', 'sha256': 'bank'}
        with patch('scripts.run_recovery_fixed_pool.read', return_value=good), \
             patch('scripts.run_recovery_fixed_pool.sha', return_value='audit-file'):
            self.assertEqual(gate_record(manifest)['historical_audit_file_sha256'], 'audit-file')
        for field in ('audit_valid', 'complete_valid', 'instrumentation_physical_parity'):
            bad = copy.deepcopy(good)
            bad[field] = False
            with patch('scripts.run_recovery_fixed_pool.read', return_value=bad):
                with self.assertRaises(ValueError): gate_record(manifest)
        bad = copy.deepcopy(good)
        bad['historical_reproduction']['full']['exact_physical_parity'] = False
        with patch('scripts.run_recovery_fixed_pool.read', return_value=bad):
            with self.assertRaises(ValueError): gate_record(manifest)
        bad = copy.deepcopy(good)
        bad['summaries']['full']['successes'] = 209
        with patch('scripts.run_recovery_fixed_pool.read', return_value=bad):
            with self.assertRaises(ValueError): gate_record(manifest)

    def test_aggregate_replays_keep_query_counts_and_common_random_schedule(self):
        observations = {f'c{i}': {pid: {c['id']: {'candidate': c['id'], 'valid': True,
            'score': float((j+i) % 5), 'cost': 70.+j, 'silent_failure': False,
            'harmful_intervention': False} for j, c in enumerate(design['conditions'])}
            for pid, design in self.designs.items()} for i in range(2)}
        before = copy.deepcopy(observations)
        result = acquisition_analysis(self.designs, observations, dict.fromkeys(self.designs, 50), 3)
        self.assertEqual(observations, before)
        self.assertEqual(len(result['replays']), 4)
        for name, total in result['totals'].items():
            self.assertEqual(total['revealed_pairs'], 36)
            self.assertEqual(total['new_invalid_labels'], 0)
            if name.startswith('random'):
                for pid in self.designs:
                    a = result['replays'][name]['c0'][pid]['decisions']
                    b = result['replays'][name]['c1'][pid]['decisions']
                    self.assertEqual([d['selected'] for d in a], [d['selected'] for d in b])


if __name__ == '__main__': unittest.main()
