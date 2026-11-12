import copy
import json
from pathlib import Path
import tempfile
import unittest

from repro.monitor_factorial.learning import reward,fitness,fit_values,learned_policy,supported,calibrate,choose,archive
from repro.monitor_factorial.transport import FactorialTransport
from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.program_learning.artifacts import original_program,write_new
from scripts.run_monitor_factorial import select_points,feedback,NOOP


def row(success=True,valid=True,tokens=0):
    return {'valid':valid,'model_wall_s':2.,'result':{'success':success,'env_steps':20,
        'public_state_queries':3,'model_tokens':tokens,'unknown_model_costs':0}}


def point(i,holding=True):
    return {'index':i,'step':12,'remaining':38,'allowed':True,'arm':0,'last_action':'move',
        'cached_state':{},'last_move':{},'features':[1.,.2,.01,1.,float(holding),.1,.7,.5,0.]}


class FactorialTests(unittest.TestCase):
    def test_invalid_physical_success_is_not_method_success_and_costs_remain(self):
        good=row();bad=row(valid=False,tokens=1000)
        self.assertAlmostEqual(reward(good),.869)
        self.assertAlmostEqual(reward(bad),-.136)
        f=fitness({'x':bad},{'x':good})
        self.assertEqual((f['successes'],f['regressions'],f['eligible']),(0,1,False))
        bad['result']['unknown_model_costs']=1
        self.assertIsNone(reward(bad))
        self.assertIsNone(reward({'valid':False,'result':None}))
        with self.assertRaises(ValueError):fitness({}, {'x':good})

    def test_cluster_weight_prevents_probe_count_dominating_scene(self):
        def sample(i,c,v):return {'id':i,'cluster':c,'action':'check','features':[0.]*9,'value':v,'evidence_sha256':'a'*64}
        samples=[sample('p','positive',1.)]+[sample(str(i),'negative',-1.) for i in range(20)]
        model=fit_values(samples)
        self.assertAlmostEqual(model['coefficients']['check'][0],0.)
        self.assertEqual(model['details']['check']['scene_clusters'],2)
        with self.assertRaises(ValueError):fit_values(samples+[samples[0]])
        self.assertFalse(supported(model['support']['check'],[1.]*9))
        bounds=copy.deepcopy(model['support']['check']);bounds['lower']=[]
        with self.assertRaises(ValueError):supported(bounds,[0.]*9)

    def test_calibration_rejects_cheaper_but_regressing_policy(self):
        baseline={'x':row(),'y':row()}
        fail={'x':row(False),'y':row()}
        choice=calibrate({-.03:fail,0.:baseline},baseline)
        self.assertEqual(choice['threshold'],0.)
        self.assertEqual(calibrate({0.:fail},baseline)['fallback'],'fixed_check')

    def test_checkpoint_acquisition_covers_late_cells(self):
        pts=[point(i) for i in range(12)];pts[6]['features'][4]=0.
        selected=select_points(pts,4)
        self.assertEqual(len(selected),4)
        self.assertIn(6,[p['index'] for p in selected]);self.assertIn(11,[p['index'] for p in selected])
        self.assertEqual(select_points([{**point(0),'remaining':0}],4),[])

    def test_A_feedback_cannot_receive_seed_allocation_model(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);write_new(out/'samples.json',[])
            r={'pair':NOOP,'always':{'x':row()},'aux':{'x':row(False)},'always_score':{'tag':'fixed'},
                'aux_score':{'tag':'learned-secret'},'model':{'tag':'model-secret'},'samples_path':'samples.json'}
            independent=json.dumps(feedback(out,{'seed':r},'A'))
            joint=json.dumps(feedback(out,{'seed':r},'joint'))
            self.assertNotIn('learned-secret',independent);self.assertNotIn('model-secret',independent)
            self.assertIn('learned-secret',joint);self.assertIn('model-secret',joint)

    def test_pareto_selection_preserves_cost_quality_tradeoff(self):
        scores={'cheap':{'eligible':True,'successes':9,'regressions':1,'utility':8.,'resource_cost':1.},
            'reliable':{'eligible':True,'successes':10,'regressions':0,'utility':7.,'resource_cost':3.},
            'dominated':{'eligible':True,'successes':9,'regressions':1,'utility':6.,'resource_cost':3.}}
        self.assertEqual(archive(scores),['cheap','reliable']);self.assertEqual(choose(scores),'reliable')

    def test_public_unsupported_state_triggers_paid_check_then_restores_policy(self):
        program=compile_boundaries(original_program(1,'NeedlePick'),NOOP,{'test':'factorial'})['program']
        model=fit_values([{'id':'a','cluster':'a','action':'repair','features':point(0)['features'],
            'value':1.,'evidence_sha256':'a'*64}])
        policy=learned_policy(model)
        with tempfile.TemporaryDirectory() as d:
            t=FactorialTransport(program,policy,Path(d)/'allocation',None)
            messages=[]
            for _ in range(2):
                _,reply=t('',{'messages':messages},75);call=reply['choices'][0]['message']['tool_calls'][0]
                messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps({'stdout':''})})
            p=point(0,holding=False)
            messages[-1]['content']=json.dumps({'stdout':'EVOLUTION_CHECKPOINT '+json.dumps(p)})
            _,reply=t('',{'messages':messages},75)
            self.assertIn("ev_intervene('check')",reply['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
            self.assertEqual(t.policy,policy);self.assertEqual(t.points[-1]['action'],'check')


if __name__=='__main__':unittest.main()
