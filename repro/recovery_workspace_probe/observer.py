"""Observe the exact native EEF command separately from the public grasp tip."""
import numpy as np

from repro.paired.scene import jsonable
from repro.program_learning.artifacts import write_new
from repro.recovery_gripper_fault.scenarios import GripperFaultRecorder


def command_geometry(eef, delta, limits, scale):
    eef, delta, limits = (np.asarray(v, dtype=float) for v in (eef, delta, limits))
    if (eef.shape != (3,) or delta.shape != (3,) or limits.shape != (3, 2)
            or not all(np.isfinite(v).all() for v in (eef, delta, limits))
            or not np.isfinite(scale) or scale <= 0 or np.any(limits[:, 0] > limits[:, 1])):
        raise ValueError('finite native geometry required')
    lower = limits[:, 0] - [0.02, 0.02, 0.]
    upper = limits[:, 1] + [0.02, 0.02, 0.08]
    intended = eef + delta * (0.01 * scale)
    clipped = np.clip(intended, lower, upper)
    return jsonable({'eef_before_world': eef, 'action_delta': delta,
                     'workspace_limits_world': limits, 'scale': scale,
                     'lower_world': lower, 'upper_world': upper,
                     'unclipped_command_world': intended, 'clipped_command_world': clipped,
                     'clipping_delta_m': (clipped-intended)/scale})


def verify_command(record, accepted):
    accepted = np.asarray(accepted, dtype=float)
    if (accepted.shape != (4, 4) or not np.isfinite(accepted).all()
            or not np.allclose(accepted[:3, 3], record['clipped_command_world'], rtol=0, atol=1e-10)):
        raise ValueError('observed native command differs from clipping calculation')


class WorkspaceRecorder(GripperFaultRecorder):
    def __init__(self, backend, spec, out):
        if backend.task != 'BiPegTransfer' or backend._n_arms != 2:
            raise ValueError('this diagnostic is frozen to the two-arm native task')
        self.workspace_records = []; self.pending = None
        super().__init__(backend, spec, out)
        self.original_set_action = backend._inner._set_action
        backend._inner._set_action = self.set_action
        for arm, psm in enumerate((backend._inner.psm1, backend._inner.psm2)):
            original = psm.move
            def move(pose, *args, _arm=arm, _psm=psm, _original=original, **kwargs):
                if self.pending is None or 'accepted_command_world' in self.pending['arms'][_arm]:
                    raise ValueError('unexpected native move outside one observed action')
                accepted = np.asarray(_psm.pose_rcm2world(pose)).copy()
                record = self.pending['arms'][_arm]
                verify_command(record, accepted)
                record['accepted_command_world'] = accepted.tolist()
                return _original(pose, *args, **kwargs)
            psm.move = move

    def set_action(self, action):
        if self.pending is not None: raise ValueError('nested native action')
        env = self.backend._inner
        applied = np.asarray(action).copy()
        if applied.shape != (10,): raise ValueError('two-arm applied action required')
        row = {'step': self.backend.env_steps(), 'applied_action': applied.tolist(), 'arms': []}
        for arm, psm in enumerate((env.psm1, env.psm2)):
            pose = np.asarray(psm.pose_rcm2world(psm.get_current_position())).copy()
            limits = env.workspace_limits1 if arm == 0 else env.workspace_limits2
            row['arms'].append({'arm': arm, 'eef_pose_before_world': pose.tolist(),
                'tip_before_world': list(self.backend._tip_pos(arm)),
                **command_geometry(pose[:3, 3], applied[arm*5:arm*5+3], limits, env.SCALING)})
        self.pending = row
        try:
            result = self.original_set_action(action)
            if not np.array_equal(action, applied): raise ValueError('native action mutated caller input')
            if not all('accepted_command_world' in arm for arm in row['arms']):
                raise ValueError('native arm command not observed')
            self.workspace_records.append(row)
            return result
        finally:
            self.pending = None

    def close(self):
        if self.closed: return
        write_new(self.out/'host_diagnostics/workspace-clips.json', self.workspace_records)
        super().close()
