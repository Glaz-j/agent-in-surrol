import tempfile
import unittest
from types import SimpleNamespace

import numpy as np

from repro.recovery_disturbance.scenarios import DisplacementRecorder, specification
from repro.program_learning.artifacts import read
from pathlib import Path


class Physics:
    def __init__(self):
        self.position = np.array([2., 0., 3.])
        self.orientation = [0., 0., 0., 1.]
        self.linear, self.angular = [0., 0., 0.], [0., 0., 0.]
        self.resets = 0
    def getBasePositionAndOrientation(self, body):
        return self.position.copy(), self.orientation[:]
    def getBaseVelocity(self, body):
        return self.linear[:], self.angular[:]
    def resetBasePositionAndOrientation(self, body, position, orientation):
        self.position = np.array(position)
        self.orientation = list(orientation)
        self.resets += 1
    def resetBaseVelocity(self, body, *, linearVelocity, angularVelocity):
        self.linear, self.angular = list(linearVelocity), list(angularVelocity)


class Backend:
    task, _scaling, _n_arms = 'NeedlePick', 5., 1
    def __init__(self):
        self.steps, self.holding = 0, False
        self._inner = SimpleNamespace(obj_id=1, goal=np.array([3., 0., 4.]), _get_obs=lambda: {})
    def env_steps(self): return self.steps
    def _step(self, action): self.steps += 1
    def _tip_pos(self, arm): return [0., 0., 0.]
    def _state_payload(self, arm): return {'holding': self.holding}
    def execute_tool(self, name, arguments): return None
    def close(self): pass


class DisturbanceTests(unittest.TestCase):
    def test_one_injection_preserves_goal_velocity_orientation_and_step_count(self):
        with tempfile.TemporaryDirectory() as directory:
            backend, physics = Backend(), Physics()
            spec = specification({'trigger_step': 2, 'delta_m': [.004, 0., 0.]}, backend.task, 50)
            recorder = DisplacementRecorder(backend, spec, directory, physics=physics)
            for _ in range(5): backend._step(np.zeros(5))
            backend.close()
            self.assertEqual(backend.steps, 5)
            self.assertEqual(physics.resets, 1)
            np.testing.assert_allclose(physics.position, [2.02, 0., 3.])
            self.assertEqual(recorder.event['step_after_injection'], 2)
            self.assertEqual(recorder.event['goal_before'], recorder.event['goal_after'])
            self.assertTrue(read(Path(directory)/'disturbance-status.json')['applied'])

    def test_zero_delta_does_not_reset_the_physics(self):
        with tempfile.TemporaryDirectory() as directory:
            backend, physics = Backend(), Physics()
            recorder = DisplacementRecorder(backend, specification(
                {'trigger_step': 1, 'delta_m': [0., 0., 0.]}, backend.task, 50), directory, physics=physics)
            for _ in range(3): backend._step(np.zeros(5))
            backend.close()
            self.assertEqual(physics.resets, 0)
            self.assertEqual(recorder.event['reason'], 'zero_delta_control')

    def test_attached_object_is_skipped_once_without_a_later_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            backend, physics = Backend(), Physics()
            recorder = DisplacementRecorder(backend, specification(
                {'trigger_step': 1, 'delta_m': [.004, 0., 0.]}, backend.task, 50), directory, physics=physics)
            backend.holding = True
            for _ in range(2): backend._step(np.zeros(5))
            backend.holding = False
            for _ in range(2): backend._step(np.zeros(5))
            backend.close()
            self.assertEqual(physics.resets, 0)
            self.assertEqual(recorder.event['reason'], 'target_attached_to_robot')

    def test_unreached_trigger_remains_in_the_scheduled_denominator(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = Backend()
            DisplacementRecorder(backend, specification(
                {'trigger_step': 6, 'delta_m': [.004, 0., 0.]}, backend.task, 50), directory, physics=Physics())
            backend._step(np.zeros(5))
            backend.close()
            status = read(Path(directory)/'disturbance-status.json')
            self.assertTrue(status['scheduled'])
            self.assertFalse(status['attempted'])

    def test_out_of_domain_specs_are_rejected(self):
        for parameters in ({'trigger_step': 0, 'delta_m': [0., 0., 0.]},
                           {'trigger_step': 6, 'delta_m': [0., 0., .001]},
                           {'trigger_step': 6, 'delta_m': [.007, 0., 0.]}):
            with self.assertRaises(ValueError): specification(parameters, 'NeedlePick', 50)


if __name__ == '__main__':
    unittest.main()
