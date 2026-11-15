import json
from pathlib import Path
import tempfile
import unittest

from repro.program_learning.artifacts import read
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose, request_bytes
from repro.repair.generation import MODEL
from repro.recovery_joint.model_audit import audit
from repro.recovery_joint.proposal import TOOL, validate_population


class GenerationAuditTests(unittest.TestCase):
    def exercise(self, root, status):
        limits = {'rollout': 0, 'model_call': 1}
        ledger = BudgetLedger(root/'proposal-budget', limits, owner='test_generation', create=True)
        submission = {'bodies': [
            {'id': 'a', 'rationale': 'fixture', 'repair_body': 'return result', 'failure_boundary': 'fixture'},
            {'id': 'b', 'rationale': 'fixture', 'repair_body': 'state = robo.state(arm=arm)\nreturn result', 'failure_boundary': 'fixture'}]}
        response = {'model': MODEL, 'usage': {'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30},
                    'choices': [{'finish_reason': 'tool_calls', 'message': {'role': 'assistant', 'tool_calls': [
                        {'type': 'function', 'function': {'name': TOOL['function']['name'], 'arguments': json.dumps(submission)}}]}}]}
        def transport(raw, timeout_s):
            return status, {}, json.dumps(response).encode()
        propose(request_bytes([{'role': 'user', 'content': 'Synthetic test, no network.'}], TOOL), TOOL,
                root/'proposals/0', ledger, validate_population, transport=transport)
        return audit(root, limits=limits, owner='test_generation')

    def test_valid_fake_provider_cost_is_reconstructed_and_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = self.exercise(root, 200)
            self.assertEqual(result['known_tokens'], 30)
            self.assertEqual(result['calls'][0]['status'], 'valid_proposal')
            path = root/'proposals/0/response.body'
            path.write_bytes(path.read_bytes()+b' ')
            with self.assertRaises(ValueError):
                audit(root, limits={'rollout': 0, 'model_call': 1}, owner='test_generation')

    def test_failed_provider_request_stays_charged_without_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = self.exercise(root, 503)
            self.assertEqual(result['budget']['consumed']['model_call'], 1)
            self.assertEqual(result['model_attempts_verified'], 1)
            self.assertEqual(result['calls'][0]['status'], 'provider_error')
            self.assertEqual(result['known_tokens'], 30)
            self.assertFalse((root/'proposals/0/submission.json').exists())


if __name__ == '__main__':
    unittest.main()
