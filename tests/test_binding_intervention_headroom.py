import copy
import unittest

from scripts.analyze_binding_intervention_dataset import decision_summary, compare_fixed_episode


class Headroom(unittest.TestCase):
    def rows(self):
        return [{'operation': op, 'paired_label_valid': True, 'success': False,
                 'remaining_steps': 20, 'remaining_queries': 4}
                for op in ('keep', 'refresh_xy', 'refresh_z', 'refresh')]

    def test_shorter_failure_is_not_efficiency(self):
        rows = self.rows(); rows[2]['remaining_steps'] = 1
        summary = decision_summary(rows, 'vector3')
        self.assertTrue(summary['no_single_binding_rescue'])
        self.assertEqual(summary['nondominated_successful_operations'], [])
        self.assertEqual(summary['ten_percent_remaining_step_saving_over_xy_proxy'], [])

    def test_completion_and_paired_success_cost_headroom(self):
        rows = self.rows(); rows[2]['success'] = True
        self.assertTrue(decision_summary(rows, 'vector3')['oracle_completion_headroom_over_xy_proxy'])
        rows[1]['success'] = True; rows[2]['remaining_steps'] = 18
        result = decision_summary(rows, 'vector3')
        self.assertFalse(result['oracle_completion_headroom_over_xy_proxy'])
        self.assertEqual(result['ten_percent_remaining_step_saving_over_xy_proxy'], ['refresh_z'])
        rows[2]['remaining_queries'] = 5
        self.assertEqual(decision_summary(rows, 'vector3')['ten_percent_remaining_step_saving_over_xy_proxy'], [])

    def test_incomplete_duplicate_and_invalid_labels(self):
        rows = self.rows()
        for changed in (rows[:-1], rows+[copy.deepcopy(rows[0])]):
            with self.assertRaises(ValueError): decision_summary(changed, 'vector3')
        rows[0]['paired_label_valid'] = False
        self.assertFalse(decision_summary(rows, 'vector3')['usable'])

    def test_scalar_proxy_is_keep_and_refresh_can_harm(self):
        rows = [r for r in self.rows() if r['operation'] in ('keep', 'refresh')]
        rows[0]['success'] = True
        result = decision_summary(rows, 'scalar')
        self.assertEqual(result['xy_proxy_operation'], 'keep')
        self.assertTrue(result['refresh_harms_keep'])

    def test_full_controller_comparison_requires_task_equivalence(self):
        baseline = {'success': True, 'env_steps': 40, 'public_state_queries': 20}
        failed = {'success': False, 'env_steps': 5, 'public_state_queries': 2}
        result = compare_fixed_episode(failed, baseline)
        self.assertFalse(result['ten_percent_episode_cost_saving'])
        self.assertTrue(result['completion_regression_vs_fixed_xy'])
        expensive_queries = {'success': True, 'env_steps': 35, 'public_state_queries': 21}
        self.assertFalse(compare_fixed_episode(expensive_queries, baseline)['ten_percent_episode_cost_saving'])
        saves_queries = {'success': True, 'env_steps': 40, 'public_state_queries': 18}
        self.assertTrue(compare_fixed_episode(saves_queries, baseline)['ten_percent_episode_cost_saving'])

    def test_unknown_costs_do_not_pass_cost_gate(self):
        baseline = {'success': True, 'env_steps': 40, 'public_state_queries': 20}
        with self.assertRaises(ValueError):
            compare_fixed_episode({'success': True, 'env_steps': None, 'public_state_queries': 5}, baseline)


if __name__ == '__main__': unittest.main()
