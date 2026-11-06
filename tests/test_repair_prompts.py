import copy
import hashlib
import json
import unittest

from repro.repair import prompts
from repro.repair.candidate import validate_candidate, SCHEMA
from repro.repair.identity import digest


class RepairPromptTests(unittest.TestCase):
    def setUp(self):
        raw=("old online budget 40\n"+prompts.API_MARKER+"public API\n# Operating knowledge\npublic knowledge\n"+
             prompts.CARD_MARKER+"- task: PegTransfer\n- seed: 0\n- object position: SECRET_INITIAL_POSE\n"
             "- task instruction (authoritative): move block\n- success means: block on peg\n"
             "- simulator step budget: 50\n").encode()
        protocol=json.dumps({'prompt_sha256':hashlib.sha256(raw).hexdigest()}).encode()
        policy={"responses":[{"role":"assistant","content":None,"tool_calls":[{"source_code":"unchanged P0 code"}]}],
                "source_evidence_sha256":{"runtime/protocol.json":hashlib.sha256(protocol).hexdigest()}}
        bundle={"bundle_sha256":"a"*64,"policies":{"PegTransfer":policy}}
        self.raw,self.bundle,self.protocol=raw,bundle,protocol
        context=prompts.make_task_context(bundle,"PegTransfer",raw,protocol)
        self.value={"task":"PegTransfer","method":"B4","round_index":0,
            "generation_context":{"task":"PegTransfer","source_bundle_sha256":"a"*64,"parent_policy_sha256":digest(policy)},
            "generation_parent":{"kind":"p0","policy_sha256":digest(policy),"responses":copy.deepcopy(policy["responses"])},
            "task_context":context,"selected_case_ids":["PRIVATE_CASE"],"case_ranks":{"PRIVATE_CASE":12},
            "feedback_package":{"model_payload":{"cases":[{"summary":{"success":False},"trace":[]} for _ in range(7)]},
                                "host_metadata":{"seed":12,"path":"PRIVATE_HOST_PATH"}}}

    def test_source_context_checks_bytes_and_omits_only_declared_scene_fields(self):
        context=self.value['task_context']
        self.assertIn('public knowledge',context['api_knowledge'])
        self.assertNotIn('old online budget',context['api_knowledge'])
        self.assertNotIn('SECRET_INITIAL_POSE',context['static_task_card'])
        self.assertNotIn('- seed:',context['static_task_card'])
        with self.assertRaisesRegex(ValueError,'independent audit'):
            prompts.make_task_context(self.bundle,'PegTransfer',self.raw+b'changed',self.protocol)
        with self.assertRaisesRegex(ValueError,'source protocol'):
            prompts.make_task_context(self.bundle,'PegTransfer',self.raw,self.protocol+b' ')

    def test_three_rich_methods_have_identical_request_bytes_and_no_host_labels(self):
        bodies=[]
        for method in ('B4','C1','A1'):
            value=copy.deepcopy(self.value); value['method']=method
            result=prompts.build_prompt(value)
            bodies.append(result['request_bytes'])
            self.assertEqual(result['metadata']['method'],method)
        self.assertTrue(all(body==bodies[0] for body in bodies))
        for forbidden in (b'PRIVATE_CASE',b'PRIVATE_HOST_PATH',b'SECRET_INITIAL_POSE'):
            self.assertNotIn(forbidden,bodies[0])
        body=json.loads(bodies[0]); self.assertEqual(body['max_tokens'],8192)
        self.assertIn('unchanged P0 code',body['messages'][1]['content'])

    def test_independent_retry_refuses_feedback_and_non_source_parent(self):
        value=copy.deepcopy(self.value); value['method']='B2'
        with self.assertRaisesRegex(ValueError,'without feedback'):
            prompts.build_prompt(value)
        value['feedback_package']=None
        result=prompts.build_prompt(value)
        self.assertNotIn(b'Public development evidence:',result['request_bytes'])
        self.assertEqual(result['metadata']['template_family'],'independent')

    def test_checker_contract_is_the_same_for_all_five_methods(self):
        contracts=[]
        for method in ('B2','B3','B4','C1','A1'):
            value=copy.deepcopy(self.value); value['method']=method
            if method=='B2':
                value['feedback_package']=None
            elif method=='B3':
                for case in value['feedback_package']['model_payload']['cases']:
                    del case['trace']
            body=json.loads(prompts.build_prompt(value)['request_bytes'])
            contract=json.loads(body['messages'][0]['content'].split('\nStatic contract:\n')[1])
            contracts.append(contract)
            self.assertEqual(contract['static_check_version'],'repair-static-v2')
            self.assertIn('100000',contract['static_checker_limits'])
            self.assertIn('recursive',contract['static_checker_limits'])
        self.assertTrue(all(contract==contracts[0] for contract in contracts))

    def test_summary_method_cannot_silently_include_rich_trace(self):
        value=copy.deepcopy(self.value); value['method']='B3'
        with self.assertRaisesRegex(ValueError,'richness'):
            prompts.build_prompt(value)
        for case in value['feedback_package']['model_payload']['cases']: del case['trace']
        self.assertIn('request_bytes',prompts.build_prompt(value))

    def test_context_or_parent_tampering_is_rejected(self):
        value=copy.deepcopy(self.value); value['task_context']['api_knowledge']+='tampered'
        with self.assertRaisesRegex(ValueError,'context identity'):
            prompts.build_prompt(value)
        value=copy.deepcopy(self.value); value['generation_parent']['responses'][0]['content']='tampered'
        with self.assertRaisesRegex(ValueError,'source parent changed'):
            prompts.build_prompt(value)

    def test_host_metadata_in_public_feedback_is_rejected(self):
        value=copy.deepcopy(self.value)
        value['feedback_package']['model_payload']['cases'][0]['summary']['seed']=12
        with self.assertRaisesRegex(ValueError,'host-only'):
            prompts.build_prompt(value)

    def test_final_capacity_is_utf8_bytes_and_never_silently_truncates(self):
        value=copy.deepcopy(self.value)
        value['feedback_package']['model_payload']['cases'][0]['summary']['detail']='汉'*50000
        result=prompts.build_prompt(value)
        self.assertTrue(result['blocked'])
        self.assertEqual(result['reason'],'input_preflight_blocked')
        self.assertGreater(result['metadata']['request_bytes'],128000)
        self.assertFalse(result['metadata']['additional_truncation'])
        self.assertNotIn('request_bytes',result)

    def test_blocked_feedback_requires_no_partial_payload_or_model_request(self):
        value=copy.deepcopy(self.value)
        value['feedback_package']={'blocked':True,'reason':'protected_feedback_exceeds_limit'}
        result=prompts.build_prompt(value)
        self.assertEqual(result['reason'],'feedback_preflight_blocked')
        self.assertNotIn('request_bytes',result)

    def test_new_parent_is_complete_and_bound_to_the_generation_context(self):
        value=copy.deepcopy(self.value)
        candidate=validate_candidate({'schema':SCHEMA,**value['generation_context'],
            'cells':[{'title':'first','code':"print('complete candidate parent')"}],
            'finish':{'status':'stuck','summary':'synthetic only'}})
        value['generation_parent']={'kind':'candidate','policy_sha256':candidate['candidate_sha256'],'candidate':candidate}
        value['generation_context']['parent_policy_sha256']=candidate['candidate_sha256']
        result=prompts.build_prompt(value)
        self.assertIn(b'complete candidate parent',result['request_bytes'])
        self.assertNotIn(b'unchanged P0 code',result['request_bytes'])
        value['generation_parent']['candidate']['cells'][0]['code']='print(1)'
        with self.assertRaisesRegex(ValueError,'hash'):
            prompts.build_prompt(value)


if __name__=='__main__': unittest.main()
