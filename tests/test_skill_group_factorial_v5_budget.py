import unittest
from scripts.run_skill_group_factorial_v5 import schedule_bound


class FactorialBudgetTests(unittest.TestCase):
    def test_full_eight_arm_schedule_includes_probes_calibration_and_tests(self):
        bound = schedule_bound(2)
        self.assertEqual(bound['components'], {'original_development': 12, 'seed_and_atomic': 192,
            'A_search': 624, 'joint_and_structure_controls': 2016, 'calibration': 252, 'evaluation': 1760})
        self.assertEqual(bound['native_executions'], 4856)
        self.assertEqual(bound['model_requests'], 8)

    def test_larger_seed_library_increases_paid_intervention_cost(self):
        self.assertEqual(schedule_bound(4)['native_executions'], 5000)


if __name__ == '__main__': unittest.main()
