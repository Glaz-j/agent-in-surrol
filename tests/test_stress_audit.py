import copy
import unittest

from repro.stress.scenarios import specification
from scripts.report_stress_suite import validate_actions


class StressActionTests(unittest.TestCase):
    def test_two_arm_gain_and_window_boundary(self):
        spec = specification("attenuation_strong")
        actions = [{"step": i, "requested": [1.0]*10,
                    "applied": [.25 if 6 <= i < 12 and k % 5 < 3 else 1.0 for k in range(10)],
                    "tip_before": [[0,0,0], [0,0,0]], "tip_after": [[1,0,0], [0,1,0]]}
                   for i in range(13)]
        self.assertEqual(validate_actions(actions, spec, 2), 26)
        changed = copy.deepcopy(actions)
        changed[6]["applied"][5] = 1.0
        with self.assertRaises(ValueError):
            validate_actions(changed, spec, 2)
        changed = copy.deepcopy(actions)
        changed[12]["applied"][0] = .25
        with self.assertRaises(ValueError):
            validate_actions(changed, spec, 2)

    def test_reject_dimension_truncation(self):
        with self.assertRaises(ValueError):
            validate_actions([{"step": 0, "requested": [1]*5, "applied": [1]*4}], specification("clean"), 1)


if __name__ == "__main__":
    unittest.main()
