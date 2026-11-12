import contextlib
import io
import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np

from repro.monitor_evolution.checkpoints import compile_boundaries,online_cell
from repro.monitor_evolution.transport import BoundaryTransport,select_action,public_cells,parse_checkpoint
from repro.program_learning.artifacts import original_program
from repro.program_learning.budget import BudgetLedger


NOOP={'id':'noop','rationale':'parity','failure_boundary':'no learned repair','policy_rules':[],
    'monitor_expression':'False','repair_body':'return result'}


def point(index=0):
    return {'index':index,'step':10,'features':[0.,1.,.5,1.,0.,.1,.8,.5,0.],
        'allowed':True,'remaining':40,'arm':0,'last_action':'move',
        'cached_state':{'step':5,'holding':False},'last_move':{'reached':False}}


class Robot:
    n_arms=2;world_scale=5
    def __init__(self):self.step=0;self.queries=0;self.holding=[False,True]
    def state(self,arm=0,step=-1):
        self.queries+=1
        return SimpleNamespace(step=self.step,steps_left=50-self.step,arm=arm,holding=self.holding[arm],
            tip_pos=(1.,2.,3.),grasp_point=(1.,2.,3.),object_pos=(1.,2.,3.),desired_goal=(2.,2.,3.),
            achieved_goal=(1.,2.,3.),world_scale=5.,place_point=(2.,2.,3.),terminated=False,truncated=False)
    def move_to(self,xyz,gripper,**kwargs):
        self.step+=2
        return SimpleNamespace(reached=False,steps_used=2,max_steps=kwargs.get('max_steps',40),final_dist=.1,
            target_xyz=xyz,final_xyz=(1.,2.,3.),terminated=False,truncated=False)
    def set_gripper(self,close=True,*,arm=0,steps=4):
        self.step+=steps;self.holding[arm]=close
        return SimpleNamespace(steps_used=steps,terminated=False,truncated=False)


class EvolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program=compile_boundaries(original_program(1,'NeedlePick'),NOOP,{'test':'synthetic'})['program']

    def transport(self,d,policy,stub=None):
        ledger=BudgetLedger(Path(d)/'budget',{'model_call':1,'rollout':0},owner='test',create=True)
        return BoundaryTransport(self.program,policy,Path(d)/'allocation',ledger,model_transport=stub),ledger

    def advance_to_first_boundary(self,t):
        messages=[]
        _,payload=t('',{'messages':messages},75)
        first=payload['choices'][0]['message']['tool_calls'][0]
        messages.append({'role':'tool','tool_call_id':first['id'],'content':json.dumps({'stdout':''})})
        _,payload=t('',{'messages':messages},75)
        source=payload['choices'][0]['message']['tool_calls'][0]
        messages.append({'role':'tool','tool_call_id':source['id'],
            'content':json.dumps({'stdout':'EVOLUTION_CHECKPOINT '+json.dumps(point())+'\n'})})
        return messages

    def test_check_is_inserted_once_without_replaying_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            t,ledger=self.transport(d,{'kind':'probe','checkpoint':0,'action':'check','max_model_calls':0})
            messages=self.advance_to_first_boundary(t)
            _,payload=t('',{'messages':messages},75)
            call=payload['choices'][0]['message']['tool_calls'][0]
            self.assertEqual(json.loads(call['function']['arguments'])['code'],"ev_intervene('check')")
            self.assertEqual(t.consumed,2)
            messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps({'stdout':'EVOLUTION_INTERVENTION {}'})})
            _,payload=t('',{'messages':messages},75)
            self.assertEqual(payload['choices'][0]['message'],t.responses[2])
            self.assertEqual(t.consumed,3);self.assertEqual(len(t.points),1)
            self.assertEqual(ledger.summary()['consumed']['model_call'],0)

    def test_real_proposer_path_keeps_online_cost_and_continuation(self):
        for valid,body in ((True,'state = robo.state()\nprint(state)'),(False,'print(robo._backend)')):
            with self.subTest(valid=valid),tempfile.TemporaryDirectory() as d:
                def stub(raw,timeout):
                    request=json.loads(raw);self.assertEqual(request['model'],'gpt-6-astra')
                    response={'model':'gpt-6-astra','usage':{'prompt_tokens':10,'completion_tokens':5,'total_tokens':15},
                        'choices':[{'finish_reason':'tool_calls','message':{'role':'assistant','tool_calls':[{'type':'function',
                            'function':{'name':'submit_online_repair','arguments':json.dumps({'rationale':'test','repair_body':body})}}]}}]}
                    return 200,[],json.dumps(response).encode()
                t,ledger=self.transport(d,{'kind':'probe','checkpoint':0,'action':'model','max_model_calls':1},stub)
                messages=self.advance_to_first_boundary(t);_,payload=t('',{'messages':messages},75)
                call=payload['choices'][0]['message']['tool_calls'][0]
                self.assertEqual(ledger.summary()['consumed']['model_call'],1)
                self.assertEqual(t.summary()['known_model_tokens'],15)
                if valid:
                    self.assertIn('ev_model_repair()',json.loads(call['function']['arguments'])['code'])
                    self.assertEqual(t.consumed,2)
                else:
                    self.assertEqual(payload['choices'][0]['message'],t.responses[2])
                    self.assertEqual(t.model_results[0]['status'],'invalid_proposal')

    def test_cell_error_aborts_instead_of_claiming_successful_continuation(self):
        with tempfile.TemporaryDirectory() as d:
            t,_=self.transport(d,{'kind':'none','max_model_calls':0})
            _,payload=t('',{'messages':[]},75);call=payload['choices'][0]['message']['tool_calls'][0]
            messages=[{'role':'tool','tool_call_id':call['id'],'content':json.dumps({'error':'synthetic error'})}]
            _,payload=t('',{'messages':messages},75)
            self.assertTrue(t.exhausted());self.assertTrue(t.aborted)
            self.assertEqual(payload['choices'][0]['message']['tool_calls'][0]['function']['name'],'finish')

    def test_allocator_masks_actions_without_observations_or_budget(self):
        p=point();policy={'kind':'fixed','action':'model','max_model_calls':1}
        self.assertEqual(select_action(policy,p,1),('continue','episode_model_budget_exhausted'))
        self.assertEqual(select_action({'kind':'fixed','action':'refresh','max_model_calls':0},p,0)[0],'continue')
        p['allowed']=False;self.assertEqual(select_action(policy,p,0),('continue','unavailable'))
        p=point();policy={'kind':'learned','coefficients':{'check':[1.]+[0.]*9,'model':[2.]+[0.]*9},'max_model_calls':0}
        self.assertEqual(select_action(policy,p,0)[0],'check')

    def test_boundary_uses_cached_state_and_correct_arm_after_gripper(self):
        p=compile_boundaries(original_program(2,'BiPegTransfer'),NOOP,{'test':'dual'})['program']
        robot=Robot();ns={'robo':robot,'np':np,'math':math};exec(p['candidate']['cells'][0]['code'],ns)
        ns['pl_observe'](0);ns['pl_observe'](1)
        with contextlib.redirect_stdout(io.StringIO()):
            ns['pl_move']([1.,2.,3.],-1,arm=0)
            ns['pl_move']([1.,2.,3.],-1,arm=1)
            ns['pl_grip'](True,arm=0)
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):ns['ev_snapshot'](1)
        row=parse_checkpoint(json.dumps({'stdout':stream.getvalue()}))
        self.assertEqual(row['arm'],0);self.assertEqual(row['features'][4],0.)
        self.assertEqual(row['features'][8],1.);self.assertEqual(robot.queries,2)
        self.assertTrue(robot.holding[0])  # True physical state was not read for this decision.

    def test_online_body_cannot_change_runtime_or_parent_variables(self):
        for body in ('ev_terminal[0] = True','global goal\ngoal = [0,0,0]','goal[0] = 9','print(robo.task)','import os'):
            with self.assertRaises(ValueError):online_cell(self.program,body)
        code=online_cell(self.program,'goal = [9,9,9]\nprint(goal)')
        self.assertTrue(code.startswith('def ev_model_repair():'))

    def test_model_source_view_contains_actual_public_calls_without_bookkeeping(self):
        cells=public_cells(self.program)
        self.assertTrue(any('robo.move_to' in c for c in cells))
        self.assertFalse(any('ev_snapshot' in c or 'pl_move' in c for c in cells))


if __name__=='__main__':unittest.main()
