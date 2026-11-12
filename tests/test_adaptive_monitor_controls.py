import copy
import unittest
from unittest.mock import patch

from scripts.run_adaptive_monitor_controls import check_bank, check_application, summarize, ECM, CLEAN, STRONG, NOVEL
from repro.adaptive_monitor.scenarios import specification
from repro.paired.suite import TASKS


class FixedControlTests(unittest.TestCase):
    def bank(self):
        parents = {i: {'task': task, 'max_episode_steps': 500 if task == 'ActiveTrack' else 50}
                   for i, task in enumerate(TASKS, 3)}
        cases = []
        for i, p in parents.items():
            conditions = [('clean', CLEAN)] + ([] if p['task'] in ECM else [('strong', STRONG), ('novel', NOVEL)])
            for seed in range(1310, 1320):
                for group, parameters in conditions:
                    spec = specification(parameters, p['task'], p['max_episode_steps'])
                    cases.append({'id': f'evaluation-p{i}-s{seed}-{group}', 'split': 'evaluation', 'program': i,
                        'seed': seed, 'condition': spec['condition'], 'condition_group': group,
                        'parameters': parameters, 'cluster': f'p{i}-s{seed}'})
        return cases, parents

    def test_frozen_bank_rejects_changed_seed_perturbation_and_missing_case(self):
        cases, parents = self.bank()
        check_bank(cases, parents)
        for key, value in [('seed', 999), ('parameters', STRONG), ('cluster', 'same-pseudoreplicate')]:
            wrong = copy.deepcopy(cases)
            wrong[0][key] = value
            with self.assertRaises(ValueError): check_bank(wrong, parents)
        with self.assertRaises(ValueError): check_bank(cases[:-1], parents)

    def test_valid_program_cannot_switch_task_source_horizon_or_parent(self):
        parent = {'task': 'NeedlePick', 'source': 1, 'bundle_path': 'source', 'bundle_file_sha256': 'file',
                  'source_policy_sha256': 'policy', 'max_episode_steps': 50, 'sha256': 'original'}
        program = {**parent, 'sha256': 'candidate', 'parent_program_sha256': 'original'}
        with patch('scripts.run_adaptive_monitor_controls.validate_program'):
            check_application(parent, {'program': program, 'status': 'generated'})
            for key, value in [('source', 0), ('max_episode_steps', 100), ('task', 'PegTransfer'), ('parent_program_sha256', 'other')]:
                with self.assertRaises(ValueError): check_application(parent, {'program': {**program, key: value}, 'status': 'generated'})
            with self.assertRaises(ValueError): check_application(parent, {'program': program, 'status': 'original_fallback'})

    def test_invalid_attempts_stay_in_denominator_and_unknown_costs_are_explicit(self):
        rows = {'ok': {'valid': True, 'result': {'success': True, 'env_steps': 5, 'public_state_queries': 2, 'total_wall_s': 1.}},
                'failed': {'valid': False, 'result': {'success': True, 'env_steps': None}},
                'missing': {'valid': False, 'result': None}}
        cases = [{'id': key, 'condition_group': 'clean'} for key in rows]
        s = summarize(rows, cases)
        self.assertEqual((s['episodes'], s['valid'], s['successes']), (3, 1, 1))
        self.assertEqual((s['known_steps'], s['unknown_steps'], s['known_queries'], s['unknown_queries']), (5, 2, 2, 2))
        with self.assertRaises(ValueError): summarize(rows, cases[:1])


if __name__ == '__main__': unittest.main()
