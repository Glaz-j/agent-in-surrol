"""Per-robot execution middleware using only public state and primitive calls.

A closed lift is probed before committing to its full trajectory. A missing
object effect triggers one grounded regrasp, subject to the original horizon.
The repair is a research prototype, not a learned or formally verified policy.
"""
from dataclasses import asdict, replace
import json
import math
from pathlib import Path


class EffectControl:
    def __init__(self, robo, out, *, mode):
        if mode not in ('contact_slow', 'effect'):
            raise ValueError('unknown effect control')
        self.robo, self.mode = robo, mode
        self.original_move = robo.move_to
        self.original_gripper = robo.set_gripper
        self.out = Path(out)
        self.out.mkdir(exist_ok=False)
        self.records = []
        self.repairs = self.repair_steps = self.probes = 0
        self.pending_close = {}
        # Instance-local override preserves the native class, toolkit and ledger.
        robo.move_to = self.move_to
        robo.set_gripper = self.set_gripper

    def record(self, **event):
        self.records.append(event)
        with (self.out/'events.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps(event, ensure_ascii=False)+'\n')

    def set_gripper(self, close=True, *, arm=0, steps=4):
        result = self.original_gripper(close, arm=arm, steps=steps)
        self.pending_close[arm] = bool(close)
        return result

    @staticmethod
    def missed_effect(before, after):
        if after.success or after.truncated or after.holding:
            return False
        if before.object_pos is None or after.object_pos is None:
            return False
        tip_gain = after.tip_pos[2]-before.tip_pos[2]
        object_gain = after.object_pos[2]-before.object_pos[2]
        return tip_gain >= .004*after.world_scale and object_gain < .25*tip_gain

    def move_to(self, xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None,
                tol=None, step_clip=None, max_steps=40):
        kwargs = dict(arm=arm, target_yaw=target_yaw, target_pitch=target_pitch,
                      tol=tol, step_clip=step_clip, max_steps=max_steps)
        before = self.robo.state(arm)
        native_clip = .004*before.world_scale
        if self.mode == 'contact_slow':
            if gripper < 0:
                kwargs['step_clip'] = min(step_clip or native_clip, native_clip)
            return self.original_move(xyz, gripper, **kwargs)
        # Scope to a trace-supported single-arm grasp followed by an upward lift.
        # Bimanual handoffs and arbitrary closed translations are not inferred.
        eligible = (self.robo.n_arms == 1 and self.pending_close.pop(arm, False)
                    and gripper < 0 and not before.holding and not before.success
                    and not before.truncated and max_steps > 2
                    and xyz[2] > before.tip_pos[2]+.004*before.world_scale)
        if not eligible:
            return self.original_move(xyz, gripper, **kwargs)
        self.probes += 1
        # Use original requested speed for the probe: splitting alone does not
        # quietly replace the controller with slower motion.
        first = self.original_move(xyz, gripper, **{**kwargs, 'max_steps':2})
        after = self.robo.state(arm)
        missed = self.missed_effect(before, after)
        self.record(kind='effect_probe', step=after.step, missed=missed,
                    before=asdict(before), after=asdict(after), target=list(xyz))
        repair_used = 0
        if missed and self.repairs < 1 and after.grasp_point is not None:
            # Reserve the original remaining lift budget plus two tail steps.
            room = min(10, after.steps_left-max(0,max_steps-first.steps_used)-2)
            speed = .003*after.world_scale
            estimate = math.ceil(math.dist(after.tip_pos,after.grasp_point)/speed)
            if estimate+5 <= room:
                self.repairs += 1
                begin = after.step
                self.original_gripper(False, arm=arm, steps=1)
                fresh = self.robo.state(arm)
                descent = self.original_move(fresh.grasp_point, 1, arm=arm,
                    target_yaw=target_yaw, target_pitch=target_pitch,
                    tol=tol, step_clip=speed, max_steps=room-5)
                if descent.reached and not self.robo.done:
                    self.original_gripper(True,arm=arm,steps=4)
                now = self.robo.state(arm)
                repair_used = now.step-begin
                self.repair_steps += repair_used
                # Preserve the goal but restore native speed for its repaired lift.
                kwargs['step_clip'] = min(step_clip or native_clip,native_clip)
                self.record(kind='grounded_regrasp', step=now.step,
                            descent_reached=descent.reached, steps=repair_used,
                            available=room, state=asdict(now))
            else:
                self.record(kind='repair_declined',step=after.step,reason='budget',
                            estimate=estimate+5,available=room)
        left = max(0,max_steps-first.steps_used)
        if left and not self.robo.done and (repair_used or not first.reached):
            final = self.original_move(xyz,gripper,**{**kwargs,'max_steps':left})
        else:
            final = first
        end = self.robo.state(arm)
        self.record(kind='effect_verified',step=end.step,holding=end.holding,
                    success=end.success,object_pos=end.object_pos,
                    repaired=bool(repair_used),target_reached=final.reached)
        # Preserve native result type and account for every physical action.
        return replace(final,start_xyz=before.tip_pos,steps_used=end.step-before.step,
                       max_steps=max_steps+repair_used)

    def accounting(self):
        return {'effect_probes':self.probes,'regrasp_attempts':self.repairs,
                'regrasp_steps':self.repair_steps,'mode':self.mode}
