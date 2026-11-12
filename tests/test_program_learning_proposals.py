import copy
import json
from pathlib import Path
import tempfile
import unittest

from repro.program_learning.artifacts import original_program,read
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose,request_bytes
from repro.program_learning.diagnosis import DIAGNOSIS_TOOL,validate_submission,candidate_program


def submission():
    experiments={}
    for index,name in enumerate(('e0','e1')):
        experiments[name]={'mechanism':'test only','changed_dependency':'test only','expected_cost':90,
            'likelihoods':{h:{o:.25 for o in ('00','01','10','11')} for h in ('h0','h1','other')},
            'cells':[{'title':'test','code':f's=robo.state()\nx={index}'}],
            'finish':{'status':'stuck','summary':'Test only'}}
    return {'hypotheses':{'h0':'a','h1':'b','other':'unmodeled'},
        'prior':{'h0':.4,'h1':.4,'other':.2},'experiments':experiments}


def response(value,**changes):
    p={'model':'gpt-6-astra','usage':{'prompt_tokens':10,'completion_tokens':20,'total_tokens':30},
        'choices':[{'finish_reason':'tool_calls','message':{'role':'assistant','tool_calls':[
        {'type':'function','function':{'name':'submit_experiments','arguments':json.dumps(value)}}]}}]}
    p.update(changes)
    return json.dumps(p).encode()


class ProposalTests(unittest.TestCase):
    def test_valid_proposal_preserves_ancestry_and_full_native_sequence(self):
        parent=original_program(0,'PegTransfer')
        result=validate_submission(submission(),parent)
        candidate=result['candidates']['e0']
        program=candidate_program(parent,candidate,{'test':'synthetic'})
        self.assertEqual(program['parent_program_sha256'],parent['sha256'])
        self.assertEqual(program['max_episode_steps'],parent['max_episode_steps'])
        self.assertEqual(len(program['responses']),2)
        self.assertIn('uncalibrated',result['prediction_model']['prediction_provenance']['kind'])

    def test_reject_identity_features_and_overconfident_predictions(self):
        parent=original_program(0,'PegTransfer')
        value=submission();value['experiments']['e0']['cells'][0]['code']='x=robo.task'
        with self.assertRaisesRegex(ValueError,'identity'):validate_submission(value,parent)
        value=submission();value['experiments']['e0']['likelihoods']['h0']={'00':0,'01':.5,'10':.25,'11':.25}
        with self.assertRaisesRegex(ValueError,'support'):validate_submission(value,parent)

    def test_invalid_submission_still_records_provider_cost_and_cannot_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);ledger=BudgetLedger(root/'budget',{'model_call':1,'rollout':0},owner='test',create=True)
            request=request_bytes([{'role':'user','content':'test'}],DIAGNOSIS_TOOL)
            def reject(value):raise ValueError('invalid')
            result=propose(request,DIAGNOSIS_TOOL,root/'attempt',ledger,reject,
                transport=lambda *args:(200,[],response(submission())))
            self.assertEqual(result['status'],'invalid_proposal')
            self.assertEqual(result['tokens']['total_tokens'],30)
            self.assertEqual(ledger.summary()['unsettled'],0)
            self.assertEqual(ledger.summary()['consumed']['model_call'],1)
            with self.assertRaises(FileExistsError):
                propose(request,DIAGNOSIS_TOOL,root/'attempt',ledger,reject,transport=lambda *args:None)

    def test_wrong_model_missing_usage_and_truncation_never_accepted(self):
        for patch in ({'model':'other-model'},{'usage':{}},{'choices':[{'finish_reason':'length'}]}):
            with self.subTest(patch=patch),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);ledger=BudgetLedger(root/'budget',{'model_call':1,'rollout':0},owner='test',create=True)
                result=propose(request_bytes([{'role':'user','content':'test'}],DIAGNOSIS_TOOL),
                    DIAGNOSIS_TOOL,root/'attempt',ledger,lambda x:x,
                    transport=lambda *args:(200,[],response(submission(),**patch)))
                self.assertNotEqual(result['status'],'valid_proposal')
                self.assertFalse((root/'attempt/submission.json').exists())

    def test_encoded_credential_never_archived(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);ledger=BudgetLedger(root/'budget',{'model_call':1,'rollout':0},owner='test',create=True)
            raw=b'{"message":"\\u0073\\u0065\\u0063\\u0072\\u0065\\u0074"}'
            result=propose(request_bytes([{'role':'user','content':'test'}],DIAGNOSIS_TOOL),
                DIAGNOSIS_TOOL,root/'attempt',ledger,lambda x:x,api_key='secret',
                transport=lambda *args:(500,[],raw))
            self.assertEqual(result['status'],'provider_error')
            self.assertIsNone(result['tokens'])
            self.assertFalse((root/'attempt/response.body').exists())


if __name__=='__main__':unittest.main()
