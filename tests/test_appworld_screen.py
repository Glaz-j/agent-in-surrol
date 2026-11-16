"""Selection and budget invariants; no task contents, environment, or model."""
import random
import unittest

from repro.appworld_screen.study import cases_for, select_tasks


class ScreenTests(unittest.TestCase):
    def test_selection_is_scenario_level_and_independent_of_global_rng(self):
        manifest = [f"scenario{i}_{j}" for i in range(19) for j in (1, 2, 3)]
        chosen = select_tasks(manifest)
        random.seed(999)
        random.random()
        self.assertEqual(chosen, select_tasks(manifest))
        self.assertEqual(len(chosen), 6)
        self.assertEqual(len({task.rsplit('_', 1)[0] for task in chosen}), 6)
        self.assertTrue(all(task.endswith('_1') for task in chosen))
        extra_variants = manifest + [f"scenario{i}_4" for i in range(19)]
        self.assertEqual(chosen, select_tasks(extra_variants))

    def test_pair_order_and_budget_are_balanced(self):
        cases = cases_for([f"scenario{i}_1" for i in range(6)])
        self.assertEqual(len(cases), 12)
        self.assertEqual(sum(case['max_model_calls'] for case in cases), 480)
        self.assertEqual(sum(case['order'] == 0 and case['effort'] == 'high' for case in cases), 3)
        self.assertEqual(sum(case['order'] == 0 and case['effort'] == 'low' for case in cases), 3)
        for index in range(0, 12, 2):
            pair = cases[index:index+2]
            self.assertEqual(pair[0]['task_id'], pair[1]['task_id'])
            self.assertEqual({case['effort'] for case in pair}, {'high', 'low'})
            self.assertTrue(all(case['split'] == 'dev' and case['budget_s'] == 900 for case in pair))

    def test_missing_scenarios_are_not_filled_by_repeated_variants(self):
        with self.assertRaises(ValueError):
            select_tasks([f"scenario{i}_{j}" for i in range(5) for j in range(10)])
        with self.assertRaises(ValueError):
            cases_for(['same_1'] * 6)


if __name__ == '__main__':
    unittest.main()
