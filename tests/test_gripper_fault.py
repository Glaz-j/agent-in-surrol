import unittest
import numpy as np

from repro.recovery_gripper_fault.scenarios import specification, transformed_action


class GripperFault(unittest.TestCase):
    def spec(self, enabled=True, arm=0, task='NeedlePick'):
        return specification({'enabled': enabled, 'arm': arm, 'start': 22, 'duration': 3}, task, 50)

    def test_exact_window_and_only_declared_channel(self):
        action = np.array([.2, -.4, .6, -.8, -1.])
        original = action.copy()
        for step in (0, 21, 25, 49): np.testing.assert_array_equal(transformed_action(action, step, self.spec()), action)
        for step in (22, 23, 24):
            expected = action.copy(); expected[4] = 1
            np.testing.assert_array_equal(transformed_action(action, step, self.spec()), expected)
        np.testing.assert_array_equal(action, original)

    def test_other_arm_and_disabled_control_are_untouched(self):
        action = np.array([.1, .2, .3, .4, -1, -.1, -.2, -.3, -.4, -1])
        expected = action.copy(); expected[9] = 1
        np.testing.assert_array_equal(transformed_action(action, 22, self.spec(arm=1, task='BiPegTransfer')), expected)
        np.testing.assert_array_equal(transformed_action(action, 22, self.spec(False, arm=1, task='BiPegTransfer')), action)

    def test_invalid_domain_and_nonfinite_actions_are_rejected(self):
        with self.assertRaises(ValueError): self.spec(arm=1)
        with self.assertRaises(ValueError): self.spec(task='ActiveTrack')
        with self.assertRaises(ValueError): specification({'enabled': True, 'arm': 0, 'start': 49, 'duration': 3}, 'NeedlePick', 50)
        with self.assertRaises(ValueError): transformed_action([0, 0, 0, 0, float('nan')], 22, self.spec())
        with self.assertRaises(ValueError): transformed_action([0]*5, 22, self.spec(arm=1, task='BiPegTransfer'))


if __name__ == '__main__': unittest.main()
