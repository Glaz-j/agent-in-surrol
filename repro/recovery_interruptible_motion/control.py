"""Split angle-free single-arm calls; preserve public Move return semantics.

Explicit orientation calls retain the native servo's internal rotation-stall
history. Simultaneous motion is never serialized. This module adds no access to
private simulator state, task identity, fault schedules or evaluator success.
"""
from dataclasses import asdict, replace
import json
from pathlib import Path


class SegmentedMotion:
    def __init__(self, robo, out, *, mode='chunk_only', chunk_steps=2):
        if mode != 'chunk_only' or chunk_steps != 2:
            raise ValueError('only the frozen two-step transparency mode is admitted')
        self.robo = robo
        self.original = robo.move_to
        self.mode = mode
        self.chunk_steps = chunk_steps
        self.out = Path(out)
        self.out.mkdir(exist_ok=False)
        self.ordinal = 0
        robo.move_to = self.move_to

    def move_to(self, xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None,
                tol=None, step_clip=None, max_steps=40):
        kwargs = dict(arm=arm, target_yaw=target_yaw, target_pitch=target_pitch,
                      tol=tol, step_clip=step_clip, max_steps=max_steps)
        segmented = target_yaw is None and target_pitch is None and int(max_steps) > self.chunk_steps
        chunks = []
        if not segmented:
            result = self.original(xyz, gripper, **kwargs)
            chunks.append(asdict(result))
        else:
            used, first = 0, None
            while used < int(max_steps):
                allowance = min(self.chunk_steps, int(max_steps)-used)
                last = self.original(xyz, gripper, **{**kwargs, 'max_steps': allowance})
                if not 0 <= last.steps_used <= allowance:
                    raise ValueError('native chunk exceeded its allocation')
                chunks.append(asdict(last))
                first = first or last
                used += last.steps_used
                if last.reached or last.terminated or last.truncated or last.steps_used < allowance:
                    break
            result = replace(last, start_xyz=first.start_xyz, steps_used=used, max_steps=int(max_steps))
        event = {'ordinal': self.ordinal, 'segmented': segmented,
            'arguments': {'xyz': list(xyz), 'gripper': gripper, **kwargs},
            'chunks': chunks, 'returned': asdict(result)}
        with (self.out/'events.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps(event, sort_keys=True, allow_nan=False)+'\n')
        self.ordinal += 1
        return result
