import contextlib
import io
import unittest
from types import SimpleNamespace
from repro.skill_roles.compiler import extract_cells
from repro.skill_learning.compiler import library


def compiled(code,scope='psm',versions=()):
    cells,graph=extract_cells([{'title':'fixture','code':code}],scope)
    prelude,_=library(graph,list(versions))
    return prelude+'\n'+cells[0]['code'],graph


class Robot:
    def __init__(self,events):self.events=events
    def move_to(self,xyz,gripper,*,arm=0,target_yaw=None,target_pitch=None,tol=None,step_clip=None,max_steps=40):
        value=(xyz,gripper,arm,target_yaw,target_pitch,tol,step_clip,max_steps)
        self.events.append(('move',value));return value
    def set_gripper(self,close,*,arm=0,steps=8):
        self.events.append(('grip',close,arm,steps));return close


class RoleTests(unittest.TestCase):
    def test_different_expression_shapes_argument_styles_and_return_usage_share_interface(self):
        codes=['robo.move_to([s.goal[0], s.goal[1], z], -1, max_steps=20)',
               'result = robo.move_to(gripper=grip, xyz=target)',
               'result = robo.move_to(point, 1, arm=1, max_steps=40)']
        graphs=[compiled(c)[1] for c in codes]
        self.assertEqual(len({next(iter(g['templates'])) for g in graphs}),1)
        self.assertEqual(graphs[0]['templates'],graphs[1]['templates'])

    def test_argument_order_side_effects_defaults_and_return_value_preserved(self):
        code="answer = robo.move_to(gripper=mark('grip', -1), max_steps=mark('steps', 7), xyz=mark('xyz', [1,2,3]))"
        observations=[]
        for text in (code,compiled(code)[0]):
            events=[]
            def mark(name,value):events.append(name);return value
            scope={'robo':Robot(events),'mark':mark}
            exec(text,scope);observations.append((events,scope['answer']))
        self.assertEqual(observations[0],observations[1])
        self.assertEqual(observations[0][0][:3],['grip','steps','xyz'])

    def test_raising_argument_preserves_prefix_and_does_not_execute_robot(self):
        code="robo.move_to(mark('xyz', [1,2,3]), fail(), max_steps=mark('late', 7))"
        observations=[]
        for text in (code,compiled(code)[0]):
            events=[]
            def mark(name,value):events.append(name);return value
            def fail():raise RuntimeError('fixture')
            with self.assertRaises(RuntimeError):exec(text,{'robo':Robot(events),'mark':mark,'fail':fail})
            observations.append(events)
        self.assertEqual(observations,[['xyz'],['xyz']])

    def test_loop_and_helper_keep_dynamic_bindings(self):
        code='def go(p):\n    return robo.move_to(p, -1)\nanswers = [go([i,0,0]) for i in range(3)]'
        values=[]
        for text in (code,compiled(code)[0]):
            events=[];scope={'robo':Robot(events)};exec(text,scope);values.append((events,scope['answers']))
        self.assertEqual(*values)

    def test_invalid_bindings_stay_in_source_and_shadowing_is_rejected(self):
        for code in ('robo.move_to(target)','robo.move_to(target,-1,xyz=other)','robo.move_to(*args)','robo.move_to(target,-1,unknown=2)'):
            _,graph=compiled(code);self.assertEqual(graph['static_calls'],0);self.assertEqual(len(graph['barriers']),1)
        for code in ('def helper(robo):\n    robo.move_to(p,-1)','robo = replacement','robo.move_to = helper','import x as robo'):
            with self.assertRaises(ValueError):compiled(code)

    def test_ecm_and_psm_interfaces_are_separate(self):
        _,a=compiled('robo.move_to(p,-1)')
        _,b=compiled('robo.move_to(p)','ecm')
        self.assertEqual(b['static_calls'],1)
        self.assertFalse(set(a['templates'])&set(b['templates']))


if __name__=='__main__':unittest.main()
