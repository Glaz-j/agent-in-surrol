"""Bounded target-object displacement after a fixed number of native steps.

The host owns this perturbation. Its identity and injection status are never
added to robot observations. Task goals, robot state and step limits are kept.
"""
import math
from pathlib import Path

import numpy as np

from repro.program_learning.artifacts import digest, write_new
from repro.deployment.measurement import Recorder as NativeRecorder
from repro.paired.scene import jsonable

TASKS = ('NeedlePick', 'PegTransfer', 'BiPegTransfer')


def specification(parameters, task, horizon):
    if task not in TASKS or type(horizon) is not int or horizon < 2:
        raise ValueError('unsupported mid-execution physical domain')
    if type(parameters) is not dict or set(parameters) != {'trigger_step', 'delta_m'}:
        raise ValueError('explicit trigger and displacement required')
    step, delta = parameters['trigger_step'], parameters['delta_m']
    if type(step) is not int or not 1 <= step < horizon:
        raise ValueError('trigger must follow step zero within the native horizon')
    if (type(delta) is not list or len(delta) != 3
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in delta)
            or abs(delta[0]) > .006 or abs(delta[1]) > .003 or delta[2] != 0):
        raise ValueError('finite bounded horizontal displacement required')
    dynamic = {'trigger_step': step, 'delta_m': [float(v) for v in delta],
               'target': 'native_task_object', 'attached_object': 'record_skip_without_retry'}
    return {'version': 'recovery-mid-execution-displacement-v1',
            'condition': 'mid-displacement-'+digest(dynamic)[:16],
            'translation_m': [0., 0., 0.], 'attenuation': None, 'dynamic': dynamic}


class DisplacementRecorder(NativeRecorder):
    def __init__(self, backend, spec, out, *, physics=None):
        if backend.task not in TASKS:
            raise ValueError('unreviewed task object')
        if physics is None:
            import pybullet as physics
        self.physics, self.out = physics, Path(out)
        self.triggered, self.event, self.closed = False, None, False
        self.original_close = backend.close
        super().__init__(backend, spec)
        backend.close = self.close
        write_new(self.out/'disturbance-plan.json', spec['dynamic'])

    def inject(self):
        backend, physics = self.backend, self.physics
        before_step = backend.env_steps()
        states = self.states()
        event = {'step': before_step, 'attempted': True, 'applied': False,
                 'public_state_before': states,
                 'prior_public_state_queries': sum(p['name'] == 'view_env_state' for p in self.primitives),
                 'requested_delta_m': self.spec['dynamic']['delta_m']}
        if any(state['holding'] for state in states):
            event['reason'] = 'target_attached_to_robot'
        else:
            body = int(backend._inner.obj_id)
            before, orientation = physics.getBasePositionAndOrientation(body)
            linear, angular = physics.getBaseVelocity(body)
            goal = np.asarray(backend._inner.goal).copy()
            delta = np.asarray(self.spec['dynamic']['delta_m']) * backend._scaling
            moved = bool(np.any(delta))
            if moved:
                physics.resetBasePositionAndOrientation(body, np.asarray(before)+delta, orientation)
                physics.resetBaseVelocity(body, linearVelocity=linear, angularVelocity=angular)
                backend._obs = backend._inner._get_obs()
            after, after_orientation = physics.getBasePositionAndOrientation(body)
            after_linear, after_angular = physics.getBaseVelocity(body)
            if (backend.env_steps() != before_step
                    or not np.array_equal(goal, np.asarray(backend._inner.goal))
                    or not np.allclose(np.asarray(after)-before, delta, atol=1e-10, rtol=0)
                    or not np.allclose(orientation, after_orientation, atol=1e-10, rtol=0)
                    or not np.allclose(linear, after_linear, atol=1e-10, rtol=0)
                    or not np.allclose(angular, after_angular, atol=1e-10, rtol=0)):
                raise ValueError('disturbance changed an undeclared physical quantity')
            event.update(applied=moved, reason='displaced' if moved else 'zero_delta_control',
                         body_id=body, world_scale=backend._scaling,
                         position_before=before, position_after=after,
                         orientation_before=orientation, orientation_after=after_orientation,
                         linear_velocity_before=linear, linear_velocity_after=after_linear,
                         angular_velocity_before=angular, angular_velocity_after=after_angular,
                         goal_before=goal, goal_after=np.asarray(backend._inner.goal),
                         step_after_injection=backend.env_steps(),
                         public_state_after=self.states())
        self.event = jsonable(event)
        write_new(self.out/'disturbance-event.json', self.event)

    def step(self, action):
        if not self.triggered and self.backend.env_steps() == self.spec['dynamic']['trigger_step']:
            self.triggered = True
            self.inject()
        super().step(action)

    def close(self):
        if not self.closed:
            self.closed = True
            write_new(self.out/'disturbance-status.json', {
                'scheduled': True, 'attempted': self.triggered,
                'applied': bool(self.event and self.event['applied']),
                'reason': self.event['reason'] if self.event else 'episode_ended_before_trigger',
                'final_env_steps': self.backend.env_steps(),
                'event_file': 'disturbance-event.json' if self.event else None})
        return self.original_close()
