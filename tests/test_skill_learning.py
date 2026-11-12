import ast
import contextlib
import copy
import io
import json
from types import SimpleNamespace
import unittest

import numpy as np
from repro.skill_learning.compiler import extract_cells,library,compile_skills,validate_structure
from repro.skill_learning.routing import fit_router,choose_version,validate_policy
from repro.skill_learning.versions import validate_skill_version
from repro.program_learning.artifacts import original_program

SPLIT={'cut_expression':'1','max_statements':1,'parameterize_literals':False}
MERGE={'cut_expression':'0','max_statements':8,'parameterize_literals':True}
OP={'id':'extra_allowance','origin':'induction','parents':[],'rationale':'fixture','failure_boundary':'fixture',
    'rules':[{'before':'robo.move_to(CAP_TARGET, max_steps=CAP_CAP)',
        'after':'robo.move_to(CAP_TARGET, max_steps=CAP_CAP+2)','selection':'all',
        'capture_types':{'CAP_TARGET':'expression','CAP_CAP':'expression'}}]}


class Robot:
    n_arms=1
    def __init__(self):self.calls=[];self.queries=0
    def move_to(self,target,max_steps=3,**kwargs):
        self.calls.append(('move',tuple(target),max_steps,kwargs));return max_steps
    def set_gripper(self,close=True,**kwargs):
        self.calls.append(('grip',close,kwargs));return close
    def state(self,arm=0):
        self.queries+=1
        return SimpleNamespace(step=len(self.calls),steps_left=50-len(self.calls),world_scale=1.,
            goal_dist=.1,tip_pos=[0.,0.,0.],grasp_point=[0.,0.,.01],holding=False)


def run(code,rule=None,versions=(),policy=None):
    robot=Robot();scope={'robo':robot,'np':np,'target':[1,2,3],'goal':[4,5,6]}
    if rule:
        cells,graph=extract_cells([{'title':'fixture','code':code}],rule)
        prelude,_=library(graph,list(versions),policy)
        code=prelude+'\n'+cells[0]['code']
    else:graph=None
    stdout=io.StringIO()
    with contextlib.redirect_stdout(stdout):exec(compile(code,'<skill-test>','exec'),scope)
    return robot,scope,graph,stdout.getvalue()


class SkillTests(unittest.TestCase):
    def test_full_skill_body_can_insert_actions_and_obeys_return_contract(self):
        code='answer = robo.move_to(target, max_steps=3)'
        _,graph=extract_cells([{'title':'fixture','code':code}],MERGE)
        key=next(iter(graph['templates']));spec=graph['templates'][key]
        version={'kind':'skill_body','id':'reacquire_then_move','parents':[],'rationale':'fixture','failure_boundary':'fixture',
            'patches':[{'skill':key,'arguments':spec['arguments'],'output_count':spec['output_count'],
                'body':'robo.set_gripper(close=True)\nresult = robo.move_to(arg0, max_steps=arg1+2)\nreturn (result,)'}]}
        validate_skill_version(version,graph['templates'],[])
        robot,scope,_,_=run(code,MERGE,[version],{'kind':'fixed','version':1})
        self.assertEqual([c[0] for c in robot.calls],['grip','move']);self.assertEqual(scope['answer'],5)
        bad=copy.deepcopy(version);bad['patches'][0]['body']='return ()'
        with self.assertRaises(ValueError):validate_skill_version(bad,graph['templates'],[])
        bad=copy.deepcopy(version);bad['patches'][0]['body']='return (source_global,)'
        with self.assertRaises(ValueError):validate_skill_version(bad,graph['templates'],[])
        bad=copy.deepcopy(version);bad['patches'][0]['body']='return (robo.task,)'
        with self.assertRaises(ValueError):validate_skill_version(bad,graph['templates'],[])

    def test_split_merge_change_real_functions_without_changing_calls_or_values(self):
        code='x = robo.move_to(target, max_steps=3)\ny = robo.set_gripper(close=True)\nresult = (x,y)'
        base,scope,_,_=run(code)
        for structure,expected in ((SPLIT,2),(MERGE,1)):
            robot,new,graph,_=run(code,structure)
            self.assertEqual(robot.calls,base.calls);self.assertEqual(new['result'],scope['result'])
            self.assertEqual(graph['static_calls'],expected)

    def test_name_and_literal_parameterization_reuses_exact_template(self):
        cells=[{'title':'a','code':'x = robo.move_to(target, max_steps=3)'},
            {'title':'b','code':'y = robo.move_to(goal, max_steps=7)'}]
        _,graph=extract_cells(cells,MERGE)
        self.assertEqual(graph['unique_skills'],1);self.assertEqual(graph['reused_calls'],1)
        self.assertNotEqual(graph['sites'][0]['bindings'],graph['sites'][1]['bindings'])
        _,separate=extract_cells(cells,{**MERGE,'parameterize_literals':False})
        self.assertEqual(separate['unique_skills'],2)
        _,psm=extract_cells(cells,MERGE,'psm');_,ecm=extract_cells(cells,MERGE,'ecm')
        self.assertNotEqual(set(psm['templates']),set(ecm['templates']))

    def test_nested_control_flow_helpers_augassign_and_mutable_aliases(self):
        code='''
def helper(point, count):
    total = 0
    for i in range(count):
        if i % 2 == 0:
            part = robo.move_to(point, max_steps=i+1)
            total += part
        else:
            robo.set_gripper(close=False)
    return total
shared = target
shared[0] += 3
answer = helper(shared, 4)
'''
        base,scope,_,_=run(code);robot,new,graph,_=run(code,MERGE)
        self.assertEqual(robot.calls,base.calls);self.assertEqual(new['answer'],scope['answer'])
        self.assertIs(new['shared'],new['target']);self.assertEqual(new['target'],scope['target'])
        self.assertTrue(graph['templates'])

    def test_shadowed_builtin_scope_is_retained(self):
        code='''
def helper(min):
    return robo.move_to(target, max_steps=min)
answer = helper(4)
'''
        base,scope,_,_=run(code);robot,new,graph,_=run(code,MERGE)
        self.assertEqual(robot.calls,base.calls);self.assertEqual(new['answer'],scope['answer'])
        self.assertTrue(any(b['reason']=='shadowed_session_binding' for b in graph['barriers']))

    def test_real_version_changes_call_and_original_remains_available(self):
        code='answer = robo.move_to(target, max_steps=3)'
        original,_,_,_=run(code,MERGE,[OP],{'kind':'fixed','version':0})
        changed,scope,_,stdout=run(code,MERGE,[OP],{'kind':'fixed','version':1})
        self.assertEqual(original.calls[0][2],3);self.assertEqual(changed.calls[0][2],5)
        self.assertEqual(scope['answer'],5);self.assertEqual(changed.queries,1)
        event=json.loads(next(x.split(' ',1)[1] for x in stdout.splitlines() if x.startswith('SKILL_ENTRY ')))
        self.assertEqual(event['version'],1);self.assertEqual(len(event['features']),10)

    def test_unknown_skill_abstains_without_query_and_no_task_identity_feature(self):
        robot,_,_,stdout=run('robo.move_to(target, max_steps=3)',MERGE,[OP],{'kind':'learned','models':{},'threshold':0.})
        self.assertEqual(robot.queries,0);self.assertEqual(robot.calls[0][2],3)
        event=json.loads(next(x.split(' ',1)[1] for x in stdout.splitlines() if x.startswith('SKILL_ENTRY ')))
        self.assertIsNone(event['features']);self.assertEqual(event['version'],0)
        self.assertEqual(set(event),{'index','skill','features','version','step','arm'})

    def test_probe_changes_only_one_dynamic_invocation(self):
        code='for i in range(3):\n    robo.move_to(target, max_steps=3)'
        robot,_,_,_=run(code,MERGE,[OP],{'kind':'probe','index':1,'version':1})
        self.assertEqual([c[2] for c in robot.calls],[3,5,3]);self.assertEqual(robot.queries,3)

    def test_competence_requires_distinct_scenes_and_abstains_outside_support(self):
        key='a'*64
        samples=[{'id':f's{i}','skill':key,'version':1,'features':[0.]*10,'value':1.,'cluster':f'c{i}',
            'evidence_sha256':'b'*64} for i in range(2)]
        self.assertFalse(fit_router(samples[:1])['models'])
        fitted=fit_router(samples);policy={'kind':'learned','models':fitted['models'],'threshold':0.}
        validate_policy(policy,1)
        self.assertEqual(choose_version(policy,key,[0.]*10,0),1)
        self.assertEqual(choose_version(policy,key,[1.]*10,0),0)
        with self.assertRaises(ValueError):fit_router(samples+samples[:1])

    def test_structure_rejects_identity_calls_and_namespace_collision(self):
        for expression in ('task == 1','robo.state()','move.__class__','[1][0]'):
            with self.assertRaises(ValueError):validate_structure({**MERGE,'cut_expression':expression})
        with self.assertRaises(ValueError):extract_cells([{'title':'x','code':'def sl_call_x():\n    pass'}],MERGE)

    def test_native_candidate_contract_on_single_dual_and_camera_sources(self):
        for task,source in (('NeedlePick',1),('BiPegTransfer',2),('ActiveTrack',0)):
            with self.subTest(task=task):
                p=original_program(source,task)
                app=compile_skills(p,MERGE,[],{'kind':'unit_test'})
                self.assertGreater(app['graph']['static_calls'],0)
                self.assertLessEqual(len(app['program']['candidate']['cells']),16)
                routed=compile_skills(p,MERGE,[OP],{'kind':'routed_unit_test'},{'kind':'probe','index':1,'version':1})
                self.assertTrue(routed['version_applications'])
                key=next(iter(app['graph']['templates']));spec=app['graph']['templates'][key]
                body='robo.state()\n'+'\n'.join(ast.unparse(n) for n in ast.parse(spec['function']).body[0].body)
                full={'kind':'skill_body','id':'observed_body','parents':[],'rationale':'fixture','failure_boundary':'fixture',
                    'patches':[{'skill':key,'arguments':spec['arguments'],'output_count':spec['output_count'],'body':body}]}
                compile_skills(p,MERGE,[full],{'kind':'native_body_test'},{'kind':'fixed','version':1})


if __name__=='__main__':unittest.main()
