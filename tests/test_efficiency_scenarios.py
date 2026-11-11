import unittest
import numpy as np

from repro.efficiency.scenarios import specification, transformed_action


class ActionInterventionTests(unittest.TestCase):
    def test_half_open_interval_and_unmodified_rotation_grip(self):
        source = np.arange(1, 11, dtype=float)
        spec = specification("attenuation")
        for step in (0, 5, 12, 49):
            np.testing.assert_array_equal(transformed_action(source, step, spec), source)
        expected = source.copy()
        expected[[0, 1, 2, 5, 6, 7]] *= .5
        for step in (6, 11):
            np.testing.assert_array_equal(transformed_action(source, step, spec), expected)
        np.testing.assert_array_equal(source, np.arange(1, 11))

    def test_clean_and_position_never_change_actions(self):
        action = np.array([.2, -.4, .3, -.6, -1.])
        for condition in ("clean", "position"):
            for step in range(50):
                np.testing.assert_array_equal(transformed_action(action, step, specification(condition)), action)

    def test_unknown_condition_rejected(self):
        with self.assertRaises(ValueError):
            specification("choose_based_on_policy")


if __name__ == "__main__":
    unittest.main()
