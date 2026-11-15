import unittest
from repro.recovery_grasp_screen.analysis import compare


class GraspGate(unittest.TestCase):
    def rows(self, success=True, valid=True, steps=40, queries=10):
        return {'a': {'valid': valid, 'success': success, 'steps': steps, 'queries': queries}}
    def test_failure_or_invalid_candidate_cannot_pass_on_speed(self):
        self.assertFalse(compare(self.rows(False, steps=1), self.rows())['transfer_screen_warranted'])
        self.assertFalse(compare(self.rows(valid=False, steps=1), self.rows())['transfer_screen_warranted'])
        self.assertFalse(compare(self.rows(False, steps=1), self.rows(False))['ten_percent_paired_success_saving'])
    def test_gain_and_joint_cost_frontier(self):
        self.assertTrue(compare(self.rows(), self.rows(False))['transfer_screen_warranted'])
        self.assertTrue(compare(self.rows(steps=36), self.rows())['transfer_screen_warranted'])
        self.assertFalse(compare(self.rows(steps=36, queries=11), self.rows())['transfer_screen_warranted'])
    def test_regression_blocks_gain_elsewhere(self):
        baseline = self.rows(); baseline['b'] = self.rows(False)['a']
        candidate = self.rows(False); candidate['b'] = self.rows()['a']
        self.assertFalse(compare(candidate, baseline)['transfer_screen_warranted'])


if __name__ == '__main__': unittest.main()
