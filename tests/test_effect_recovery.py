import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
import unittest

from repro.effect_recovery.control import EffectControl


@dataclass(frozen=True)
class State:
    step:int=0
    steps_left:int=50
    tip_pos:tuple=(0.,0.,0.)
    object_pos:tuple=(0.,0.,0.)
    grasp_point:tuple=(0.,0.,0.)
    holding:bool=False
    success:bool=False
    truncated:bool=False
    world_scale:float=1.


@dataclass(frozen=True)
class Move:
    reached:bool=False
    steps_used:int=0
    start_xyz:tuple=(0.,0.,0.)
    max_steps:int=0


class Robot:
    n_arms=1
    done=False
    def __init__(self,state=State(),follows=False):
        self.s,self.follows=state,follows
        self.calls=[]
    def state(self,arm=0):
        return self.s
    def set_gripper(self,close=True,*,arm=0,steps=4):
        self.calls.append(('gripper',close,steps))
        self.s=replace(self.s,step=self.s.step+steps,steps_left=self.s.steps_left-steps)
    def move_to(self,xyz,gripper,**kw):
        steps=min(2,kw['max_steps'])
        before=self.s
        pos=tuple(xyz) if xyz[2]<=self.s.tip_pos[2] else (0.,0.,self.s.tip_pos[2]+.004*steps)
        self.s=replace(self.s,step=self.s.step+steps,steps_left=self.s.steps_left-steps,
                       tip_pos=pos,object_pos=pos if self.follows else self.s.object_pos)
        self.calls.append(('move',gripper,kw))
        return Move(reached=pos==tuple(xyz),steps_used=steps,start_xyz=before.tip_pos,max_steps=kw['max_steps'])


class EffectTests(unittest.TestCase):
    def make(self,robot,mode='effect'):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        return EffectControl(robot,Path(folder.name)/'effect',mode=mode)
    def test_holding_false_is_not_failure_when_object_follows(self):
        a=State();b=replace(a,tip_pos=(0,0,.008),object_pos=(0,0,.006))
        self.assertFalse(EffectControl.missed_effect(a,b))
    def test_no_progress_is_not_lift_evidence(self):
        self.assertFalse(EffectControl.missed_effect(State(),State()))
    def test_terminal_and_holding_veto(self):
        for field in ('holding','success','truncated'):
            after=replace(State(),tip_pos=(0,0,.01),**{field:True})
            self.assertFalse(EffectControl.missed_effect(State(),after))
    def test_budget_declines_regrasp_and_preserves_original_steps(self):
        robot=Robot(State(steps_left=12));c=self.make(robot)
        robot.set_gripper(True,steps=1)
        robot.move_to([0,0,.05],-1,max_steps=10)
        self.assertEqual(c.repairs,0)
        self.assertTrue(any(e['kind']=='repair_declined' for e in c.records))
    def test_missing_effect_gets_one_repair_and_true_step_total(self):
        robot=Robot();c=self.make(robot)
        robot.set_gripper(True,steps=4)
        start=robot.s.step
        result=robot.move_to([0,0,.05],-1,max_steps=12)
        self.assertEqual(c.repairs,1)
        self.assertLessEqual(c.repair_steps,10)
        self.assertEqual(result.steps_used,robot.s.step-start)
        robot.set_gripper(True,steps=1)
        robot.move_to([0,0,.05],-1,max_steps=12)
        self.assertEqual(c.repairs,1)
    def test_existing_grasp_not_opened(self):
        robot=Robot(State(holding=True));c=self.make(robot)
        robot.set_gripper(True,steps=1)
        robot.move_to([0,0,.05],-1,max_steps=12)
        self.assertEqual(c.probes,0)
        self.assertFalse(any(x[0]=='gripper' and x[1] is False for x in robot.calls))
    def test_slow_contact_control_only_caps_closed_motion(self):
        robot=Robot();c=self.make(robot,'contact_slow')
        robot.move_to([0,0,.01],1,step_clip=.008,max_steps=3)
        self.assertEqual(robot.calls[-1][2]['step_clip'],.008)
        robot.move_to([0,0,.02],-1,step_clip=.008,max_steps=3)
        self.assertEqual(robot.calls[-1][2]['step_clip'],.004)
        self.assertEqual(c.probes,0)
    def test_instance_override_leaves_other_robots_untouched(self):
        first,second=Robot(),Robot();self.make(first)
        self.assertEqual(second.move_to.__func__,Robot.move_to)


if __name__=='__main__':
    unittest.main()
