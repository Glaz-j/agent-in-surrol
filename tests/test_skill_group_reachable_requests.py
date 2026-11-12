import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import read
from repro.skill_group_reachable import continual, search


REJECTION = {'status': 'provider_error', 'error_type': 'ConnectionError', 'error_stage': 'transport'}


class RevisedRequestTests(unittest.TestCase):
    def check_request(self, raw, tool, prefix):
        request = json.loads(raw)
        self.assertEqual(request['tools'], [tool])
        self.assertIn('BOTH candidates must use EXACTLY', request['messages'][0]['content'])
        self.assertIn(prefix, request['messages'][0]['content'])
        properties = tool['function']['parameters']['properties']['candidates']['items']['properties']
        self.assertEqual(properties['structure']['properties']['max_statements']['enum'], [4])
        self.assertIn(prefix, properties['id']['pattern'])

    def test_factorial_request_and_validator_share_fixed_structure_namespace(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            with patch.object(search, 'feedback_view', return_value={}), patch.object(search, 'propose', return_value=REJECTION) as call:
                candidates, ref = search.generate(out, {'proposal_timeout_s': 10}, [], {}, {}, branch='fixed', round_index=1,
                    fixed_structure=continual.FIXED_STRUCTURE, ledger=None, api_key='fixture')
            raw, tool, _, _, validator = call.call_args.args
            self.check_request(raw, tool, 'fixed_r1_')
            self.assertEqual(read(out/'search/fixed/round1/request.planned.json'), json.loads(raw))
            self.assertEqual(candidates, []); self.assertIsNone(ref)
            with self.assertRaisesRegex(ValueError, 'outside this request namespace'):
                validator({'candidates': [{'id': 'fixed_r0_old', 'structure': continual.FIXED_STRUCTURE}]})

    def test_continual_request_has_order_branch_stage_namespace_and_keeps_rejection(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            with patch.object(continual, 'make_view', return_value={}), patch.object(continual, 'propose', return_value=REJECTION) as call:
                candidates, ref, rejection = continual.generate(out, {'proposal_timeout_s': 10}, [], {}, continual.ORIGINAL,
                    order_index=2, new_programs=(3, 4), branch='fixed', stage=1, label='order2/fixed/stage1',
                    rejected=None, registry={'candidate_ids': [], 'version_ids': []}, ledger=None, api_key='fixture')
            raw, tool, _, _, validator = call.call_args.args
            self.check_request(raw, tool, 'o2_fixed_s1_')
            self.assertEqual(candidates, []); self.assertIsNone(ref)
            self.assertEqual(read(out/'search/order2/fixed/stage1/rejection.json'), rejection)
            self.assertEqual(rejection['status'], 'provider_error')
            with self.assertRaisesRegex(ValueError, 'outside this request namespace'):
                validator({'candidates': [{'id': 'o2_fixed_s0_old', 'structure': continual.FIXED_STRUCTURE}]})


if __name__ == '__main__': unittest.main()
