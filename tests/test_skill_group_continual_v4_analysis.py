import unittest
from scripts.analyze_skill_group_continual_v4 import paired, partition, costs


def row(success, steps=10, queries=2, valid=True):
    return {'valid': valid, 'result': {'success': success, 'env_steps': steps, 'public_state_queries': queries}}


class ContinualAnalysisTests(unittest.TestCase):
    def test_rejected_and_unknown_calls_remain_in_costs(self):
        entries = [{'claim': {'kind': 'model_call'}, 'receipt': {'status': 'invalid_proposal', 'costs': {'tokens': 300, 'wall_s': 2}}},
                   {'claim': {'kind': 'model_call'}, 'receipt': {'status': 'timeout', 'costs': {'tokens': None, 'wall_s': 10}}}]
        result = costs(entries)['model_call']
        self.assertEqual(result['attempts'], 2)
        self.assertEqual(result['costs']['tokens'], {'known_sum': 300, 'unknown_attempts': 1})
        self.assertEqual(result['costs']['wall_s']['known_sum'], 12)

    def test_equal_total_success_can_hide_old_task_regression(self):
        before = {'old': row(True), 'new': row(False)}
        after = {'old': row(False, 14), 'new': row(True, 8)}
        both = paired(before, after, ['old', 'new'])
        self.assertEqual(both['reference_successes'], both['candidate_successes'])
        self.assertEqual((both['repairs'], both['regressions']), (1, 1))
        self.assertEqual(paired(before, after, ['old'])['regressions'], 1)
        self.assertEqual(both['env_steps']['difference'], 2)

    def test_future_tasks_and_camera_fallback_are_separate(self):
        cases = [{'id': str(i), 'program': i} for i in range(3, 13)]
        order = [[3, 4], [5, 6], [7, 8]]
        groups = partition(cases, order, 1)
        self.assertEqual(groups, {'old': ['3', '4'], 'new': ['5', '6'], 'future': ['7', '8'],
                                  'camera_fallback': ['9', '10', '11', '12']})
        self.assertEqual(partition(cases, order, 2)['future'], [])

    def test_unknown_cost_and_invalid_success_are_not_silently_positive(self):
        before = {'x': row(True)}; after = {'x': row(True, steps=None, valid=False)}
        result = paired(before, after, ['x'])
        self.assertEqual(result['candidate_successes'], 0)
        self.assertEqual(result['regressions'], 1)
        self.assertIsNone(result['env_steps']['difference'])


if __name__ == '__main__': unittest.main()
