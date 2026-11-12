import json
import math
from pathlib import Path
import tempfile
import unittest

from repro.program_learning.active import ActiveDiagnosis
from repro.program_learning.analysis import analyze
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.operators import induce_template,apply_template


def messages(code):
    return [{'tool_calls':[{'function':{'name':'python','arguments':json.dumps({'code':code})}}]}]


class DependencyTests(unittest.TestCase):
    def test_cross_cell_data_dependency_and_effect_order(self):
        r=analyze(messages('s=robo.state()\ng=s.grasp_point')+messages('robo.move_to(g,1)'))
        edges={(x['producer'],x['consumer'],x['kind']) for x in r['edges']}
        self.assertIn((0,1,'read_after_write'),edges)
        self.assertIn((1,2,'read_after_write'),edges)
        self.assertIn((0,2,'robot_effect_order'),edges)

    def test_alpha_equivalence_does_not_erase_api_or_numeric_differences(self):
        a=analyze(messages('s=robo.state()\ng=s.grasp_point\nrobo.move_to(g,1)'))
        b=analyze(messages('q=robo.state()\nx=q.grasp_point\nrobo.move_to(x,1)'))
        self.assertEqual([n['alpha_sha256'] for n in a['nodes']],[n['alpha_sha256'] for n in b['nodes']])
        c=analyze(messages('q=robo.state()\nx=q.place_point\nrobo.move_to(x,-1)'))
        self.assertNotEqual(a['nodes'][-1]['alpha_sha256'],c['nodes'][-1]['alpha_sha256'])
        self.assertNotEqual(a['nodes'][1]['alpha_sha256'],c['nodes'][1]['alpha_sha256'])

    def test_aliases_and_mutations_do_not_look_independent(self):
        r=analyze(messages('a=[1,2]\nb=a\nb.append(3)\na[0]=4\nx=a[0]'))
        self.assertTrue(r['nodes'][1]['opaque'])
        self.assertTrue(r['nodes'][2]['opaque'])
        self.assertIn('a',r['nodes'][3]['writes'])
        self.assertTrue(any(e['consumer']==4 and e['producer']==3 for e in r['edges']))

    def test_control_flow_keeps_scope_atomic(self):
        r=analyze(messages('if robo.state().holding:\n    target=robo.state().place_point\n    robo.move_to(target,-1)'))
        self.assertEqual(len(r['nodes']),1)
        self.assertTrue(r['nodes'][0]['compound'])


def hypothesis_model():
    return {'schema':'intervention-hypotheses-v1','prediction_provenance':{'kind':'unit_test_only'},
        'prior':{'stale':.5,'speed':.5},'experiments':{
        'refresh':{'expected_cost':2.,'likelihoods':{'stale':{'gain':.9,'no_gain':.1},'speed':{'gain':.1,'no_gain':.9}}},
        'expensive':{'expected_cost':10.,'likelihoods':{'stale':{'gain':1.,'no_gain':0.},'speed':{'gain':0.,'no_gain':1.}}},
        'uninformative':{'expected_cost':.1,'likelihoods':{'stale':{'gain':.5,'no_gain':.5},'speed':{'gain':.5,'no_gain':.5}}}}}


class AcquisitionTests(unittest.TestCase):
    def test_cost_sensitive_choice_and_no_information_stop(self):
        d=ActiveDiagnosis(hypothesis_model())
        self.assertEqual(d.choose(20)['selected']['experiment'],'refresh')
        self.assertIsNone(d.choose(1)['selected'])
        self.assertAlmostEqual(d.information_gain('uninformative'),0)

    def test_noisy_updates_need_distinct_pairs_and_threshold_support(self):
        d=ActiveDiagnosis(hypothesis_model())
        d.observe('refresh','gain',pair_cluster='scene-a',attempt_ids=['a0','a1'],evidence_sha256='a'*64)
        self.assertAlmostEqual(d.posterior['stale'],.9)
        self.assertFalse(d.stopping()['stop'])
        with self.assertRaises(ValueError):
            d.observe('refresh','gain',pair_cluster='scene-a',attempt_ids=['a2','a3'],evidence_sha256='b'*64)
        d.observe('refresh','gain',pair_cluster='scene-b',attempt_ids=['b0','b1'],evidence_sha256='b'*64)
        self.assertTrue(d.stopping()['stop'])
        self.assertAlmostEqual(d.posterior['stale'],81/82)

    def test_miscalibrated_impossible_outcome_is_not_silently_smoothed(self):
        m=hypothesis_model();m['prior']={'stale':1.,'speed':0.}
        d=ActiveDiagnosis(m)
        with self.assertRaisesRegex(ValueError,'falsifies'):
            d.observe('expensive','no_gain',pair_cluster='new',attempt_ids=['x','y'],evidence_sha256='a'*64)
        self.assertEqual(d.history,[])

    def test_missing_prediction_provenance_is_rejected(self):
        m=hypothesis_model();m['prediction_provenance']={}
        with self.assertRaises(ValueError):ActiveDiagnosis(m)


class BudgetTests(unittest.TestCase):
    def test_failure_and_unsettled_call_both_consume_budget(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'ledger';limits={'model_call':2,'rollout':1}
            b=BudgetLedger(root,limits,owner='diagnosis/joint/replicate0',create=True)
            a=b.claim('model_call','a'*64)
            b.settle(a,status='provider_error',evidence_sha256='b'*64,costs={'tokens':None})
            b.claim('model_call','c'*64)
            reopened=BudgetLedger(root,limits,owner='diagnosis/joint/replicate0')
            with self.assertRaises(RuntimeError):reopened.claim('model_call','d'*64)
            self.assertEqual(reopened.summary()['unsettled'],1)
            self.assertEqual(reopened.summary()['consumed']['model_call'],2)

    def test_no_duplicate_settlement_or_budget_increase(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'ledger';b=BudgetLedger(root,{'model_call':0,'rollout':1},owner='a',create=True)
            c=b.claim('rollout','a'*64)
            b.settle(c,status='task_failure',evidence_sha256='b'*64,costs={'steps':50})
            with self.assertRaises(FileExistsError):
                b.settle(c,status='completed',evidence_sha256='c'*64,costs={'steps':10})
            with self.assertRaises(ValueError):BudgetLedger(root,{'model_call':0,'rollout':2},owner='a')


class RewriteTests(unittest.TestCase):
    def examples(self):
        return [
          {'before':'target=np.array(s.grasp_point)\nrobo.move_to(target,1)',
           'after':'s=robo.state()\ntarget=np.array(s.grasp_point)\nrobo.move_to(target,1)',
           'evidence_ref':'synthetic-unit-example-a'},
          {'before':'point=np.array(obs.grasp_point)\nrobo.move_to(point,1)',
           'after':'obs=robo.state()\npoint=np.array(obs.grasp_point)\nrobo.move_to(point,1)',
           'evidence_ref':'synthetic-unit-example-b'}]

    def test_induced_rewrite_transfers_names_and_retains_prefix_suffix(self):
        operator=induce_template(self.examples())
        code='x=7\ng=np.array(view.grasp_point)\nrobo.move_to(g,1)\nprint(x)'
        result=apply_template(code,operator)
        self.assertEqual(len(result),1)
        self.assertIn('view = robo.state()',result[0]['code'])
        self.assertTrue(result[0]['code'].startswith('x = 7'))
        self.assertTrue(result[0]['code'].endswith('print(x)'))
        self.assertEqual(operator['status'],'unvalidated')

    def test_mismatched_role_and_effect_do_not_match(self):
        operator=induce_template(self.examples())
        self.assertEqual(apply_template('g=np.array(s.grasp_point)\nrobo.move_to(other,1)',operator),[])
        self.assertEqual(apply_template('g=np.array(s.grasp_point)\nrobo.move_to(g,-1)',operator),[])

    def test_new_local_variable_is_fresh_and_shared_in_replacement(self):
        examples=[]
        for i,(state,target,tmp) in enumerate((('s','g','probe'),('obs','point','check'))):
            before=f'{target}=np.array({state}.grasp_point)\nrobo.move_to({target},1)'
            after=f'{tmp}=robo.state()\n{target}=np.array({tmp}.grasp_point)\nrobo.move_to({target},1)'
            examples.append({'before':before,'after':after,'evidence_ref':f'synthetic-{i}'})
        operator=induce_template(examples)
        rewritten=apply_template('repair_fresh0_0=12\ng=np.array(s.grasp_point)\nrobo.move_to(g,1)',operator)[0]['code']
        self.assertIn('repair_fresh0_1 = robo.state()',rewritten)
        self.assertIn('np.array(repair_fresh0_1.grasp_point)',rewritten)

    def test_ungrounded_output_variation_is_rejected(self):
        examples=self.examples()
        examples[0]['after']+='\nrobo.set_gripper(True,steps=3)'
        examples[1]['after']+='\nrobo.set_gripper(True,steps=5)'
        with self.assertRaises(ValueError):induce_template(examples)


if __name__=='__main__':unittest.main()
