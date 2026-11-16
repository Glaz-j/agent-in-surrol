import copy
import unittest
from repro.program_learning.artifacts import ROOT, read
from scripts.analyze_grasp_motion_frames import motion


class MotionFrames(unittest.TestCase):
    def test_temporal_relative_features_survive_global_translation(self):
        path = ROOT/'runs/recovery-grasp-repair-pilot-v2-20261116/regrasp_xy/source-100-BiPegTransfer-fault/public_trace.json'
        call = next(c for c in read(path) if c['name'] == 'move_to' and c['before'][c['arguments']['arm']]['step'] == 23)
        moved = copy.deepcopy(call); offset = [3.5, -2.0, 0.75]
        moved['arguments']['xyz'] = [a+b for a, b in zip(moved['arguments']['xyz'], offset)]
        for when in ('before', 'after'):
            for state in moved[when]:
                for key in ('tip_pos', 'grasp_point'):
                    state[key] = [a+b for a, b in zip(state[key], offset)]
        a, b = motion(call), motion(moved)
        for key in a:
            if isinstance(a[key], list):
                for x, y in zip(a[key], b[key]): self.assertAlmostEqual(x, y, places=12)
            elif isinstance(a[key], float): self.assertAlmostEqual(a[key], b[key], places=12)
            else: self.assertEqual(a[key], b[key])
        self.assertTrue(a['reached_command_target'])
        self.assertGreater(a['tip_to_live_grasp_m'], 0.01)
        self.assertGreater(sum(x*x for x in a['grasp_displacement_m'])**0.5, 0.005)


if __name__ == '__main__': unittest.main()
