import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repro.diagnosis_operator.learning import BRANCHES,schedule,shortlist,pair_value,predicted_choice,public_feedback
from repro.diagnosis_operator.proposal import validate_predictions,prediction_tool
from repro.program_learning.active import ActiveDiagnosis


def predictions():
    prior={'h0':.45,'h1':.45,'other':.1}
    p={}
    for i in range(3):
        p[f'p{i}']={'hypotheses':{'h0':'budget','h1':'geometry','other':'unmodeled'},'prior':prior,
            'experiments':{'informative':{'expected_cost':80,'likelihoods':{
                'h0':{'00':.1,'01':.8,'10':.05,'11':.05},
                'h1':{'00':.8,'01':.1,'10':.05,'11':.05},
                'other':{'00':.25,'01':.25,'10':.25,'11':.25}}},
                'uninformative':{'expected_cost':80,'likelihoods':{h:{'00':.25,'01':.25,'10':.25,'11':.25} for h in prior}}}}
    return {'programs':p}


class DiagnosisOperatorTests(unittest.TestCase):
    def test_stack_freezes_before_active_feedback_but_joint_evolves_after_it(self):
        from scripts import run_diagnosis_operator_factorial as runner
        def exercise(branch):
            calls=[];counter=[0]
            def request(out,m,label,system,tool,view,validator,ledger,key):
                calls.append((label,copy.deepcopy(view)))
                if label.endswith('evolution'):
                    n=counter[0];counter[0]+=1
                    return {'operators':[{'id':f'e{n}_{i}'} for i in range(3)]},{'path':'fixture','sha256':'a'*64}
                return {'models':{}},{'path':'fixture','sha256':'b'*64}
            def acquire(out,m,branch,stage,si,population,refs,models,records,ledger):
                for i in stage['pairs']:
                    for p in range(3):
                        records.append({'id':f'{p}/{i}','program':p,'operator':next(iter(population)),
                            'value':1.,'outcome':'01','valid':True,'acquisition':'active' if stage['active'] else 'random',
                            'original':{},'intervention':{}})
            with tempfile.TemporaryDirectory() as directory,patch.object(runner,'request',side_effect=request),patch.object(runner,'acquire',side_effect=acquire),patch.object(runner,'predict_view',return_value={}):
                out=Path(directory);m={'schedule':{branch:schedule(branch)}}
                runner.branch_search(out,m,branch,{}, {'operators':[{'id':f'seed{i}'} for i in range(3)]},{'path':'fixture'},None,None)
                if branch=='stack':self.assertTrue((out/'learning/stack/frozen-library.json').exists())
            return [view['prospective_feedback']['paired_outcomes'] for label,view in calls if label.endswith('evolution')]
        stack=exercise('stack');joint=exercise('joint')
        self.assertEqual([len(x) for x in stack],[0,3]);self.assertEqual([len(x) for x in joint],[0,6])
        self.assertTrue(all(r['acquisition']=='random' for r in stack[1]))
        self.assertTrue(all(r['acquisition']=='active' for r in joint[1]))

    def test_equal_pair_slots_and_no_evolution_after_stack_active_acquisition(self):
        for branch in BRANCHES:
            s=schedule(branch)
            self.assertEqual([i for phase in s for i in phase['pairs']],[0,1,2,3])
            self.assertLessEqual(sum(phase['evolve']+phase['active'] for phase in s),4)
        stack=schedule('stack');first_active=next(i for i,s in enumerate(stack) if s['active'])
        self.assertTrue(all(not s['active'] for s in stack[:first_active]))
        self.assertTrue(all(not s['evolve'] for s in stack[first_active:]))
        joint=schedule('joint');self.assertTrue(all(s['evolve'] and s['active'] for s in joint))

    def test_active_updates_use_paired_evidence_and_reject_reuse(self):
        value=validate_predictions(predictions(),['informative','uninformative'])
        model=value['models']['p0'];d=ActiveDiagnosis(model)
        self.assertEqual(d.choose(100)['selected']['experiment'],'informative')
        update=d.observe('informative','01',pair_cluster='fresh',attempt_ids=['original','changed'],evidence_sha256='a'*64)
        self.assertGreater(update['posterior_after']['h0'],update['posterior_before']['h0'])
        with self.assertRaises(ValueError):d.observe('informative','01',pair_cluster='fresh',attempt_ids=['other1','other2'],evidence_sha256='b'*64)
        self.assertIsNone(d.choose(20)['selected'])

    def test_prediction_contract_cannot_add_an_operator_or_zero_likelihood(self):
        p=predictions()
        with self.assertRaises(ValueError):validate_predictions(p,['informative'])
        p['programs']['p0']['experiments']['informative']['likelihoods']['h0']={'00':0.,'01':.9,'10':.05,'11':.05}
        with self.assertRaises(ValueError):validate_predictions(p,['informative','uninformative'])
        p=predictions();p['programs']['p0']['experiments']['informative']['expected_cost']=101
        with self.assertRaises(ValueError):validate_predictions(p,['informative','uninformative'])

    def test_single_trace_choice_uses_only_pre_outcome_predictions(self):
        models=validate_predictions(predictions(),['informative','uninformative'])['models']
        choice=predicted_choice(models)
        self.assertEqual(choice['selected'],'informative')
        self.assertEqual(set(choice['scores']),{'informative','uninformative'})
        self.assertIn('no prospective outcomes',choice['scope'])

    def test_shortlist_has_no_credit_for_invalid_or_untried_programs(self):
        records=[{'operator':'tested','program':0,'value':1.,'outcome':'01'},
            {'operator':'invalid','program':1,'value':None,'outcome':None}]
        s=shortlist(records,{'tested':{},'invalid':{},'untried':{}},2)
        self.assertEqual(s['selected'],['tested'])
        self.assertAlmostEqual(s['scores']['tested']['program_balanced_gain'],1/3)
        good={'valid':True,'result':{'success':True,'env_steps':40,'public_state_queries':3}}
        costly={'valid':True,'result':{'success':True,'env_steps':40,'public_state_queries':8}}
        self.assertAlmostEqual(pair_value(good,costly),-.05)
        costly['valid']=False;self.assertIsNone(pair_value(good,costly))

    def test_feedback_keeps_early_and_late_cells_and_excludes_host_state(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'native_runtime').mkdir();(p/'host_diagnostics').mkdir()
            (p/'host_diagnostics/observation.json').write_text('{"hidden":"privileged"}')
            messages=[{'role':'system','content':'system secret'},{'role':'assistant','content':'assistant secret'},
                {'role':'tool','content':'FIRST '+('x'*4000)+' FIRST END'}, {'role':'tool','content':'LAST'}]
            (p/'native_runtime/messages.json').write_text(json.dumps(messages))
            feedback=public_feedback(p,600)
            self.assertEqual(len(feedback['outputs']),2)
            self.assertTrue(feedback['outputs'][0]['content'].startswith('FIRST'))
            self.assertTrue(feedback['outputs'][0]['content'].endswith('FIRST END'))
            self.assertEqual(feedback['outputs'][1]['content'],'LAST')
            self.assertNotIn('privileged',json.dumps(feedback));self.assertNotIn('secret',json.dumps(feedback))


if __name__=='__main__':unittest.main()
