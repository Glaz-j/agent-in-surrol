import itertools
import unittest
from collections import Counter

from repro.online_screen.study import TASKS, matrix


class ScreenDesignTests(unittest.TestCase):
    def check_design(self, names):
        cases = matrix(dict.fromkeys(names))
        self.assertEqual(len(cases), 30 * len(names))
        self.assertEqual(len({c['id'] for c in cases}), len(cases))
        scenes = {(task, seed) for task in TASKS for seed in (860010, 860011, 860012)}
        for name in names:
            arm = [c for c in cases if c['method'] == name]
            self.assertEqual({(c['task'], c['seed']) for c in arm}, scenes)
            self.assertEqual(Counter(c['within_block_position'] for c in arm),
                             dict.fromkeys(range(len(names)), 30 // len(names)))
        for block in range(30):
            rows = [c for c in cases if c['scene_block'] == block]
            self.assertEqual(len({(c['task'], c['seed']) for c in rows}), 1)
            self.assertEqual([c['within_block_position'] for c in rows], list(range(len(names))))
            self.assertEqual({c['method'] for c in rows}, set(names))
        for a, b in itertools.combinations(names, 2):
            before = 0
            for block in range(30):
                order = [c['method'] for c in cases if c['scene_block'] == block]
                before += order.index(a) < order.index(b)
            self.assertEqual(before, 15)
        self.assertTrue(all(c['split'] == 'independent_screen' and c['condition'] == 'clean' for c in cases))

    def test_three_arms_have_identical_scenes_and_balanced_order(self):
        self.check_design(('native_high', 'native_low', 'gepa_high'))

    def test_gepa_exclusion_preserves_two_arm_balance(self):
        self.check_design(('native_high', 'native_low'))


if __name__ == '__main__':
    unittest.main()
