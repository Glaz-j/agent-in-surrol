import contextlib
import io
import json
import math
import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np

from repro.monitor_learning.compiler import compile_pair,validate_pair,FEATURES
from repro.monitor_learning.learning import fit_value,calibration,runtime_valid
from repro.program_learning.artifacts import original_program


def pair():
    return {'id':'noop','rationale':'test','failure_boundary':'test','policy_rules':[],
            'monitor_expression':'False','repair_body':'return result'}


class FakeRobot:
    n_arms=1;world_scale=5
    def __init__(self):self.step=0;self.queries=0
    def state(self,arm=0,step=-1):
        self.queries+=1
        return SimpleNamespace(step=self.step,steps_left=50-self.step,holding=self.step>0,terminated=False,truncated=False)
    def move_to(self,*args,**kwargs):
        self.step+=3
        return SimpleNamespace(steps_used=3,reached=False,final_dist=.01,terminated=False,truncated=False)
    def set_gripper(self,close=True,*,arm=0,steps=4):
        self.step+=steps;return SimpleNamespace(steps_used=steps)


class MonitorTests(unittest.TestCase):
    def test_completed_conversation_with_cell_error_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'tool_turns.json'
            result={'status':'completed','error':None,'responses_consumed':2,'responses_available':2}
            process={'exit_code':0,'timed_out':False}
            p.write_text(json.dumps([{'ok':False,'sandbox_flags':[]}]))
            self.assertFalse(runtime_valid(d,result,process))
            p.write_text(json.dumps([{'ok':True,'sandbox_flags':[]}]))
            self.assertTrue(runtime_valid(d,result,process))
            result['responses_consumed']=1
            self.assertFalse(runtime_valid(d,result,process))

    def test_native_candidate_compiles_for_single_and_dual_arm_sources(self):
        for task,source in (('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2)):
            result=compile_pair(original_program(source,task),pair(),'never',{'test':'synthetic'})
            self.assertEqual(result['program']['max_episode_steps'],50)
            self.assertFalse(result['policy_edits'])

    def test_cached_features_precede_paid_observation(self):
        p=compile_pair(original_program(1,'NeedlePick'),pair(),'always',{'test':'synthetic'})
        code=p['program']['candidate']['cells'][0]['code'];robot=FakeRobot()
        namespace={'robo':robot,'np':np,'math':math};exec(code,namespace)
        namespace['pl_observe']()
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):namespace['pl_move']([1,2,3],-1,max_steps=6)
        event=json.loads(stream.getvalue().split('MONITOR_EVENT ')[1])
        self.assertEqual(event['features'][4],0.0)  # cached holding=False
        self.assertEqual(event['features'][5],3/50)
        self.assertEqual(event['step'],3)
        self.assertEqual(robot.queries,2)  # native initial + actual paid check
        self.assertFalse(event['cache_miss'])
        self.assertTrue(event['check'])

    def test_never_adds_no_queries_and_preserves_gripper_defaults(self):
        p=compile_pair(original_program(1,'NeedlePick'),pair(),'never',{'test':'synthetic'})
        robot=FakeRobot();namespace={'robo':robot,'np':np,'math':math}
        exec(p['program']['candidate']['cells'][0]['code'],namespace)
        namespace['pl_observe']()
        with contextlib.redirect_stdout(io.StringIO()):namespace['pl_move']([1,2,3],-1)
        namespace['pl_grip']()
        self.assertEqual(robot.queries,1);self.assertEqual(robot.step,7)

    def test_pure_monitor_and_compiler_owned_state_boundaries(self):
        for expr in ('robo.state().holding','state.task == "NeedlePick"','(state.holding := True)'):
            p=pair();p['monitor_expression']=expr
            with self.assertRaises((ValueError,SyntaxError)):validate_pair(p)
        p=pair();p['repair_body']='pl_counter[0] = 999\nreturn result'
        with self.assertRaises(ValueError):validate_pair(p)

    def test_value_fit_groups_dependent_probes_and_rejects_duplicates(self):
        samples=[{'pair_id':str(i),'features':[float(i%2)]+[0.]*7,'value':float(i%2),
            'cluster':str(i//2),'evidence_sha256':'a'*64} for i in range(6)]
        fitted=fit_value(samples)
        self.assertEqual(fitted['cluster_count'],3)
        self.assertGreater(fitted['coefficients'][1],0)
        with self.assertRaises(ValueError):fit_value(samples+[samples[0]])

    def test_calibration_does_not_trade_a_regression_for_cheaper_queries(self):
        r={'a':{'success':True,'env_steps':20,'public_state_queries':5}}
        good={'a':{'success':True,'env_steps':20,'public_state_queries':4}}
        cheap_bad={'a':{'success':False,'env_steps':1,'public_state_queries':0}}
        result=calibration({'0':good,'1':cheap_bad},r)
        self.assertEqual(result['selected_threshold'],0.)
        self.assertEqual(calibration({'1':cheap_bad},r)['fallback'],'always')


if __name__=='__main__':unittest.main()
