import json
from pathlib import Path
import unittest

from repro.program_learning.artifacts import read,digest
from repro.recovery_suffix_synthesis.feedback import payload,request
from repro.recovery_suffix_synthesis.proposal import BRANCHES,TOOL,validate_population

ROOT=Path(__file__).resolve().parents[1]


class SuffixSynthesisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read(ROOT/'results/recovery-failure-distribution-v1-20261116/projected-feedback-v1.json')

    def test_matched_branches_share_exact_feedback_and_all_requests_fit(self):
        before=digest(self.data)
        self.assertEqual(payload(self.data,'matched_context'),payload(self.data,'matched_blind'))
        for branch in BRANCHES:
            raw=request(self.data,branch)
            self.assertLessEqual(len(raw),128000)
            self.assertEqual(json.loads(raw)['tools'],[TOOL])
        self.assertEqual(digest(self.data),before)

    def test_unfed_does_not_leak_comparator_outcome_prose(self):
        control=payload(self.data,'unfed_context')
        self.assertNotIn('execution_feedback',control)
        self.assertEqual(set(control['stronger_fixed_comparator']),{'role','wrapper_python'})
        self.assertEqual(control['source_programs'],self.data['model_payload']['source_programs'])
        self.assertNotIn('all_48_outcomes',json.dumps(control))

    def test_identifier_constraint_does_not_spread_to_code(self):
        p=TOOL['function']['parameters']['properties']['programs']['items']['properties']
        self.assertEqual(p['id']['maxLength'],40)
        self.assertNotIn('maxLength',p['repair_body'])
        self.assertNotIn('pattern',p['monitor_expression'])

    def test_blind_branch_rejects_runtime_context_access(self):
        def entry(name,body):
            return dict(id=name,repair_body=body,monitor_expression='True',rationale='Probe.',failure_boundary='Unvalidated.')
        value={'programs':[entry('first','if continuation[0]:\n    return result\nreturn result'),
            entry('second','if budget < 3:\n    return result\nreturn result')]}
        validate_population(value,'matched_context')
        with self.assertRaises(ValueError):validate_population(value,'matched_blind')


if __name__=='__main__':unittest.main()
