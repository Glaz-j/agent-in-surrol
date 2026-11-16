"""Yield a stalled held-object translation; preserve every paid observation.

This is a fixed comparator, not a learned recovery program. Its journal records
all native API calls so that zero-step repeated-target suppression is auditable.
"""
from dataclasses import asdict, replace
import json
import math
from pathlib import Path


class ProgressMotion:
    def __init__(self, robo, out):
        self.robo = robo
        self.original_move, self.original_state = robo.move_to, robo.state
        self.original_grip, self.original_both = robo.set_gripper, robo.move_to_both
        self.out = Path(out); self.out.mkdir(exist_ok=False)
        self.native_index = self.move_index = 0
        self.stopped = None
        robo.move_to, robo.state = self.move_to, self.state
        robo.set_gripper, robo.move_to_both = self.grip, self.both

    def record(self, kind, value):
        with (self.out/'events.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'kind': kind, **value}, sort_keys=True, allow_nan=False)+'\n')

    def native(self, name, arguments, result):
        self.record('native', {'index': self.native_index, 'name': name,
            'arguments': arguments, 'returned': asdict(result)})
        self.native_index += 1
        return result

    def state(self, arm=0, step=-1):
        result = self.original_state(arm=arm, step=step)
        return self.native('view_env_state', {'arm': int(arm), 'step': int(step)}, result)

    def grip(self, close=True, *, arm=0, steps=4):
        self.stopped = None
        result = self.original_grip(close, arm=arm, steps=steps)
        return self.native('set_gripper', {'close': bool(close), 'arm': int(arm), 'steps': int(steps)}, result)

    def both(self, xyz0, gripper0, xyz1, gripper1, *, target_angle0=None,
             target_angle1=None, tol=None, step_clip=None, max_steps=40):
        self.stopped = None
        args = dict(xyz0=list(xyz0), gripper0=float(gripper0), xyz1=list(xyz1), gripper1=float(gripper1),
            target_angle0=target_angle0, target_angle1=target_angle1, tol=tol, step_clip=step_clip, max_steps=int(max_steps))
        return self.native('move_to_both', args, self.original_both(**args))

    def move_to(self, xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None,
                tol=None, step_clip=None, max_steps=40):
        args = dict(xyz=list(xyz), gripper=float(gripper), arm=int(arm), target_yaw=target_yaw,
            target_pitch=target_pitch, tol=tol, step_clip=step_clip, max_steps=int(max_steps))
        signature = {k: v for k, v in args.items() if k != 'max_steps'}
        start_native = self.native_index
        segmented = target_yaw is None and target_pitch is None and int(max_steps) > 2
        previous = self.stopped
        self.stopped = None
        chunks, probes, reason = [], [], 'native_passthrough'
        if segmented and previous is not None and signature == previous['signature']:
            last = previous['result']
            result = replace(last, start_xyz=last.final_xyz, steps_used=0, max_steps=int(max_steps))
            reason = 'repeat_stagnation'
            self.stopped = previous
        else:
            used, first = 0, None
            while True:
                allowance = min(2, int(max_steps)-used) if segmented else int(max_steps)
                kwargs = {k: v for k, v in args.items() if k not in ('xyz', 'gripper')}
                kwargs['max_steps'] = allowance
                native_args = {k: v for k, v in args.items() if k not in ('target_yaw', 'target_pitch')}
                native_args.update(max_steps=allowance, target_angle=target_yaw if target_yaw is not None else target_pitch)
                last = self.original_move(xyz, gripper, **kwargs)
                self.native('move_to', native_args, last)
                if not 0 <= last.steps_used <= max(0, allowance):
                    raise ValueError('native movement exceeded allocated budget')
                chunks.append(asdict(last)); first = first or last; used += last.steps_used
                if not segmented:
                    break
                if last.reached or last.terminated or last.truncated or last.steps_used < allowance:
                    reason = 'native_end'; break
                if used >= int(max_steps):
                    reason = 'budget'; break
                # No private workspace limit, evaluator label or source identity.
                low_motion = math.dist(last.start_xyz, last.final_xyz) <= 0.0005*self.robo.world_scale
                if gripper < 0 and last.steps_used == 2 and low_motion:
                    state = self.state(arm=arm)
                    probes.append({'native_index': self.native_index-1, 'holding': state.holding,
                        'terminated': state.terminated, 'truncated': state.truncated})
                    if state.holding and not state.terminated and not state.truncated:
                        reason = 'holding_stagnation'; break
            result = replace(last, start_xyz=first.start_xyz, steps_used=used, max_steps=int(max_steps))
            if reason == 'holding_stagnation':
                self.stopped = {'signature': signature, 'result': result}
        self.record('move', {'index': self.move_index, 'arguments': args, 'segmented': segmented,
            'native_start': start_native, 'native_stop': self.native_index, 'chunks': chunks,
            'probes': probes, 'reason': reason, 'returned': asdict(result)})
        self.move_index += 1
        return result
