import unittest

from scripts.analyze_monitor_cost_frontier import summarize, frontier


def row(success, steps, queries, valid=True, tokens=0, unknown=0):
    return {'valid': valid, 'result': {'success': success, 'env_steps': steps,
            'public_state_queries': queries, 'model_calls': 0, 'model_tokens': tokens,
            'unknown_model_costs': unknown}}


class CostFrontierTests(unittest.TestCase):
    def test_failures_and_invalid_successes_remain_in_cost_denominator(self):
        result = summarize([row(True, 2, 1), row(False, 50, 8), row(True, 9, 3, valid=False)])
        self.assertEqual((result['episodes'], result['successes'], result['invalid']), (3, 1, 1))
        self.assertEqual(result['costs']['steps']['mean_per_attempt'], 61/3)

    def test_unknown_usage_is_not_a_free_model(self):
        arms = {'known': summarize([row(True, 2, 1, tokens=10)]),
                'unknown': summarize([row(True, 1, 1, tokens=0, unknown=1)])}
        self.assertEqual(frontier(arms, ['tokens'])['excluded_unknown_cost'], ['unknown'])
        self.assertIsNone(arms['unknown']['costs']['tokens']['mean_per_attempt'])
        self.assertEqual(frontier(arms, ['steps'])['frontier_arms'], ['unknown'])

    def test_a_single_resource_winner_need_not_dominate_jointly(self):
        arms = {'fast': summarize([row(True, 1, 9)]), 'observant': summarize([row(True, 3, 2)]),
                'worse': summarize([row(False, 4, 10)])}
        self.assertEqual(frontier(arms, ['steps'])['frontier_arms'], ['fast'])
        self.assertEqual(frontier(arms, ['queries'])['frontier_arms'], ['observant'])
        self.assertEqual(frontier(arms, ['steps', 'queries'])['frontier_arms'], ['fast', 'observant'])

    def test_equal_points_survive_and_different_denominators_are_rejected(self):
        arms = {'one': summarize([row(True, 2, 1)]), 'two': summarize([row(True, 2, 1)])}
        self.assertEqual(frontier(arms, ['steps'])['frontier_arms'], ['one', 'two'])
        arms['two'] = summarize([row(True, 2, 1), row(True, 2, 1)])
        with self.assertRaisesRegex(ValueError, 'denominators'):
            frontier(arms, ['steps'])

    def test_missing_and_nonfinite_costs_do_not_enter_a_frontier(self):
        result = summarize([{'valid': False, 'result': None}])
        self.assertEqual(frontier({'missing': result}, ['steps'])['excluded_unknown_cost'], ['missing'])
        for bad in (-1, float('nan'), float('inf'), True):
            with self.assertRaisesRegex(ValueError, 'invalid measured cost'):
                summarize([row(False, bad, 1)])


if __name__ == '__main__':
    unittest.main()
