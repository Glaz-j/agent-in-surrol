"""Override only a declared gripper channel during a bounded physical window.

The robot receives normal public observations. The fault schedule is host-only.
No object teleportation, goal edits, contact-constraint edits or extra simulator
steps are used. This models an actuator command failure, not natural slip.
"""
from pathlib import Path
import numpy as np

from repro.program_learning.artifacts import digest, write_new
from repro.deployment.measurement import Recorder as NativeRecorder
from repro.paired.scene import jsonable

TASKS = ('NeedlePick', 'PegTransfer', 'BiPegTransfer')


def specification(parameters, task, horizon):
    if task not in TASKS or type(horizon) is not int or horizon < 2:
        raise ValueError('reviewed manipulation domain and native horizon required')
    if type(parameters) is not dict or set(parameters) != {'enabled', 'arm', 'start', 'duration'}:
        raise ValueError('explicit bounded gripper-fault parameters required')
    enabled, arm, start, duration = (parameters[k] for k in ('enabled', 'arm', 'start', 'duration'))
    if type(enabled) is not bool or type(arm) is not int or arm not in range(2 if task == 'BiPegTransfer' else 1):
        raise ValueError('valid enable flag and robot arm required')
    if type(start) is not int or type(duration) is not int or not 1 <= start < horizon or not 1 <= duration <= 6 or start+duration > horizon:
        raise ValueError('fault window must fit the native horizon and six-step limit')
    fault = {'enabled': enabled, 'arm': arm, 'start_step': start, 'stop_step_exclusive': start+duration, 'command': 1.0}
    return {'version': 'bounded-gripper-command-fault-v1', 'condition': 'gripper-fault-'+digest(fault)[:16],
            'translation_m': [0.0, 0.0, 0.0], 'attenuation': None, 'jaw_override': fault}


def transformed_action(action, step, spec):
    if type(step) is not int or step < 0: raise ValueError('nonnegative native action clock required')
    applied = np.asarray(action, dtype=np.float64).copy()
    if applied.shape not in ((5,), (10,)) or not np.isfinite(applied).all():
        raise ValueError('finite native single/dual-arm action required')
    fault = spec['jaw_override']; index = 5*fault['arm']+4
    if index >= len(applied): raise ValueError('fault arm absent from action')
    if fault['enabled'] and fault['start_step'] <= step < fault['stop_step_exclusive']:
        applied[index] = fault['command']
    return applied


class GripperFaultRecorder(NativeRecorder):
    def __init__(self, backend, spec, out):
        if backend.task not in TASKS: raise ValueError('unreviewed backend')
        self.out = Path(out); self.fault_steps = []; self.closed = False
        self.original_close = backend.close
        super().__init__(backend, spec)
        if self.spec['jaw_override']['arm'] >= backend._n_arms: raise ValueError('backend arm mismatch')
        backend.close = self.close
        write_new(self.out/'gripper-fault-plan.json', spec['jaw_override'])

    def step(self, action):
        backend = self.backend; step = backend.env_steps(); fault = self.spec['jaw_override']
        before = [np.asarray(backend._tip_pos(arm)) for arm in range(backend._n_arms)]
        active = bool(fault['enabled'] and fault['start_step'] <= step < fault['stop_step_exclusive'])
        prior_state = self.states() if active else None
        goal = np.asarray(backend._inner.goal).copy() if active else None
        applied = transformed_action(action, step, self.spec)
        self.original_step(applied)
        if backend.env_steps() == step: return
        after = [np.asarray(backend._tip_pos(arm)) for arm in range(backend._n_arms)]
        for arm in range(backend._n_arms): self.path_world[arm] += float(np.linalg.norm(after[arm]-before[arm]))
        self.actions.append(jsonable({'step': step, 'requested': action, 'applied': applied,
                                     'tip_before': before, 'tip_after': after}))
        if active:
            unchanged = np.array_equal(goal, np.asarray(backend._inner.goal))
            self.fault_steps.append(jsonable({'step': step, 'arm': fault['arm'],
                'requested_jaw': action[5*fault['arm']+4], 'applied_jaw': applied[5*fault['arm']+4],
                'command_changed': bool(action[5*fault['arm']+4] != applied[5*fault['arm']+4]),
                'before': prior_state, 'after': self.states(),
                'goal_before': goal, 'goal_after': np.asarray(backend._inner.goal),
                'goal_unchanged': unchanged}))
            if not unchanged: raise ValueError('task goal changed during declared gripper-only fault')

    def close(self):
        if self.closed: return
        self.closed = True
        write_new(self.out/'gripper-fault-events.json', self.fault_steps)
        write_new(self.out/'gripper-fault-status.json', {
            'scheduled': self.spec['jaw_override'], 'observed_window_steps': len(self.fault_steps),
            'changed_command_steps': sum(e['command_changed'] for e in self.fault_steps),
            'holding_loss_steps': [e['step'] for e in self.fault_steps
                if e['before'][e['arm']]['holding'] and not e['after'][e['arm']]['holding']],
            'scope': 'Observed command overrides and public holding transitions; no natural-slip or recovery claim.'})
        self.original_close()
