import unittest
import numpy as np
from repro.recovery_workspace_probe.observer import command_geometry, verify_command


class WorkspaceProbeTests(unittest.TestCase):
    def test_clip_is_eef_command_and_does_not_modify_inputs(self):
        eef = np.array([2.8, .015, 3.55]); delta = np.array([0., .4, 0.])
        limits = np.array([[2.5, 3.], [-.25, 0.], [3.48, 3.78]])
        copies = [v.copy() for v in (eef, delta, limits)]
        r = command_geometry(eef, delta, limits, 5.)
        self.assertAlmostEqual(r['unclipped_command_world'][1], .035)
        self.assertAlmostEqual(r['clipped_command_world'][1], .02)
        self.assertAlmostEqual(r['clipping_delta_m'][1], -.003)
        for before, after in zip(copies, (eef, delta, limits)):
            np.testing.assert_array_equal(before, after)

    def test_accepts_only_observed_clipped_command(self):
        r = command_geometry([2.8, .015, 3.55], [0., .4, 0.], [[2.5, 3.], [-.25, 0.], [3.48, 3.78]], 5.)
        pose = np.eye(4); pose[:3, 3] = r['clipped_command_world']; verify_command(r, pose)
        pose[1, 3] = .035
        with self.assertRaises(ValueError): verify_command(r, pose)

    def test_interior_and_invalid_geometry(self):
        r = command_geometry([.5, .5, .5], [0., 0., 0.], [[0., 1.]]*3, 1.)
        self.assertEqual(r['clipping_delta_m'], [0., 0., 0.])
        for scale in (0., -1., float('nan')):
            with self.assertRaises(ValueError): command_geometry([0.]*3, [0.]*3, [[0., 1.]]*3, scale)

if __name__ == '__main__': unittest.main()
