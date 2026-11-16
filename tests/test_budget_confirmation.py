import unittest
from collections import Counter

from repro.budget_confirmation.study import matrix, TASKS, SEEDS
from repro.budget_confirmation.statistics import clopper_pearson, paired_binary
from scripts.audit_budget_confirmation import adoption_gate


class ConfirmationTests(unittest.TestCase):
    def test_full_scene_coverage_and_balance_within_every_task(self):
        cases = matrix()
        self.assertEqual(len(cases), 200)
        self.assertEqual(len({c['id'] for c in cases}), 200)
        self.assertFalse(set(SEEDS) & {860000, 860001, 860002, 860003, 860010, 860011, 860012})
        for task in TASKS:
            for method in ('native_high', 'native_low'):
                rs = [c for c in cases if c['task'] == task and c['method'] == method]
                self.assertEqual({c['seed'] for c in rs}, set(SEEDS))
                self.assertEqual(Counter(c['within_block_position'] for c in rs), {0: 5, 1: 5})
        for i in range(0, len(cases), 2):
            a, b = cases[i:i + 2]
            self.assertEqual((a['task'], a['seed'], a['scene_block']), (b['task'], b['seed'], b['scene_block']))
            self.assertNotEqual(a['method'], b['method'])

    def test_zero_losses_still_have_positive_uncertainty(self):
        stats = paired_binary([{'h': True, 'l': True}] * 100, 'h', 'l')
        self.assertAlmostEqual(stats['one_sided_95_upper_new_loss_rate'], 1 - .05**.01)
        self.assertLess(stats['conservative_95_interval'][0], -.04)
        self.assertGreater(stats['conservative_95_interval'][1], .04)
        self.assertFalse(stats['formal_noninferiority_established'])

    def test_exact_interval_endpoints_and_symmetry(self):
        self.assertAlmostEqual(clopper_pearson(0, 100)[1], 1 - .025**.01)
        self.assertAlmostEqual(clopper_pearson(100, 100)[0], .025**.01)
        a, b = clopper_pearson(3, 100), clopper_pearson(97, 100)
        self.assertAlmostEqual(a[0], 1 - b[1])
        self.assertAlmostEqual(a[1], 1 - b[0])

    def test_unknown_outcomes_do_not_become_failures_or_successes(self):
        with self.assertRaises(ValueError):
            paired_binary([{'h': True, 'l': None}], 'h', 'l')

    def test_call_only_saving_does_not_satisfy_confirmation(self):
        comp = {'no_paired_new_environment_or_protocol_failure': True,
                'output_saving_at_least_10_percent_without_more_calls_or_input': False,
                'componentwise_cost_nonincrease': True,
                'reported_cost_bucket_deltas': {'uncached_input_tokens': -100, 'cached_input_tokens': 0, 'output_tokens': 0}}
        self.assertFalse(all(adoption_gate(comp).values()))
        comp['output_saving_at_least_10_percent_without_more_calls_or_input'] = True
        self.assertTrue(all(adoption_gate(comp).values()))
        comp['reported_cost_bucket_deltas'] = None
        self.assertFalse(all(adoption_gate(comp).values()))


if __name__ == '__main__':
    unittest.main()
