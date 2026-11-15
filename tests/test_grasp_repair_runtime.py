import math
from types import SimpleNamespace
import unittest
import numpy as np

from repro.recovery_grasp_repair.baseline import BODY as OLD
from repro.recovery_grasp_repair_v2.baseline import BODY
from repro.recovery_joint.compiler import validate_body


class NativeCapStub:
    def __init__(self):
        self.step = 30; self.tip = np.array([0., 0., .18]); self.calls = []; self.closed = False
    def state(self, arm=0):
        return SimpleNamespace(step=self.step, steps_left=50-self.step, arm=arm,
            world_scale=5., grasp_point=(0., 0., 0.), object_yaw=0., holding=False,
            terminated=False, truncated=self.step >= 50)
    def move_to(self, target, *, step_clip, max_steps, **kwargs):
        if not 0 < step_clip <= .05: raise ValueError('native per-step limit')
        assert 0 < max_steps <= 6
        distance = float(np.max(np.abs(np.asarray(target)-self.tip)))
        steps = min(max_steps, math.ceil(distance/step_clip))
        self.step += steps; reached = distance <= step_clip*max_steps
        if reached: self.tip = np.array(target)
        self.calls.append((step_clip, max_steps, steps))
        return SimpleNamespace(reached=reached, terminated=False, truncated=self.step >= 50)
    def set_gripper(self, close, *, arm, steps):
        assert steps == 2
        self.step += steps; self.closed = close


def run_body(body):
    robo = NativeCapStub(); namespace = {'np': np, 'robo': robo}
    signature = 'state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget'
    exec('def repair('+signature+'):\n'+'\n'.join('    '+line for line in body.splitlines()), namespace)
    state = robo.state(); result = SimpleNamespace(reached=True, terminated=False, truncated=False)
    namespace['repair'](state, state, result, [0., 0., .18], -1, 0, None, None, None, .04, 6, 20)
    return robo


class GraspRuntime(unittest.TestCase):
    def test_v1_rejection_is_reproduced(self):
        with self.assertRaisesRegex(ValueError, 'native per-step limit'): run_body(OLD)
    def test_v2_runs_full_sequence_with_native_cap_and_reserve(self):
        validate_body(BODY)
        robo = run_body(BODY)
        self.assertEqual(len(robo.calls), 3)
        self.assertTrue(robo.closed)
        self.assertLessEqual(robo.step-30, 14)
        self.assertGreaterEqual(50-robo.step, 4)
        self.assertTrue(all(0 < cap <= .05 for cap, _, _ in robo.calls))


if __name__ == '__main__': unittest.main()
