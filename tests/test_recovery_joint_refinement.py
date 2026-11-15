import copy
import json
from pathlib import Path
import tempfile
import unittest

from repro.program_learning.artifacts import read
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose
from repro.repair.generation import MODEL
from repro.recovery_joint.proposal import TOOL
from repro.recovery_joint.model_audit import audit
from repro.recovery_joint.feedback import views
from scripts.run_recovery_joint_refinement import (
    inventory, verify_inventory, planned_requests, validate_new_population)
from tests.test_recovery_joint_feedback import fixture


class RefinementTests(unittest.TestCase):
    def test_new_bodies_remain_unedited_and_can_independently_recur_across_arms(self):
        objects, cases, records, probes = fixture()
        v = views(objects, {}, '', cases, records, probes)
        p = {'bodies': [
            {'id': 'new_one', 'rationale': 'fixture', 'repair_body': 'result = robo.move_to(target, gripper=gripper, arm=arm, max_steps=1)\nreturn result', 'failure_boundary': 'fixture'},
            {'id': 'new_two', 'rationale': 'fixture', 'repair_body': 'result = robo.move_to(target, gripper=gripper, arm=arm, max_steps=2)\nreturn result', 'failure_boundary': 'fixture'}]}
        original = copy.deepcopy(p)
        for arm in ('matched', 'no_new_feedback'):
            self.assertEqual(validate_new_population(p, v[arm]), original)
        p['bodies'][0]['id'] = v['matched']['used_candidate_ids'][0]
        with self.assertRaisesRegex(ValueError, 'reused recovery identifier'):
            validate_new_population(p, v['matched'])

    def test_only_training_feedback_differs_and_both_requests_have_same_controls(self):
        objects, cases, records, probes = fixture()
        v = views(objects, {}, 'public API', cases, records, probes)
        requests = {k: json.loads(b) for k, b in planned_requests(v).items()}
        self.assertEqual({k: x for k, x in requests['matched'].items() if k != 'messages'},
                         {k: x for k, x in requests['no_new_feedback'].items() if k != 'messages'})
        v['no_new_feedback']['native_horizon'] = 100
        with self.assertRaisesRegex(ValueError, 'outcome-independent'):
            planned_requests(v)

    def test_donor_snapshot_detects_mutation_and_added_attempts_but_not_lock(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            p = root/'data.json'
            p.write_text('original')
            snapshot = inventory(root)
            (root/'.suite.lock').write_text('live lock is not evidence')
            verify_inventory(root, snapshot)
            (root/'extra-claim.json').write_text('unaccounted attempt')
            with self.assertRaisesRegex(ValueError, 'inventory'):
                verify_inventory(root, snapshot)
            (root/'extra-claim.json').unlink()
            p.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'inventory'):
                verify_inventory(root, snapshot)

    def test_initial_behavior_duplicate_is_rejected_and_stays_charged(self):
        objects, cases, records, probes = fixture()
        v = views(objects, {}, '', cases, records, probes)['matched']
        population = {'bodies': [
            {'id': 'new_a', 'rationale': 'fixture', 'repair_body': '# only renamed\n'+v['initial_library'][0]['body'], 'failure_boundary': 'fixture'},
            {'id': 'new_b', 'rationale': 'fixture', 'repair_body': 'result = robo.move_to(target, gripper=gripper, arm=arm, max_steps=2)\nreturn result', 'failure_boundary': 'fixture'}]}
        with self.assertRaisesRegex(ValueError, 'initial body AST'):
            validate_new_population(copy.deepcopy(population), v)
        response = {'model': MODEL, 'usage': {'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30},
                    'choices': [{'finish_reason': 'tool_calls', 'message': {'role': 'assistant', 'tool_calls': [
                        {'type': 'function', 'function': {'name': TOOL['function']['name'], 'arguments': json.dumps(population)}}]}}]}
        calls = []
        def transport(raw, timeout_s):
            calls.append(raw)
            return 200, {}, json.dumps(response).encode()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            limits = {'rollout': 0, 'model_call': 1}
            ledger = BudgetLedger(root/'proposal-budget', limits, owner='test_refinement', create=True)
            raw = planned_requests(views(objects, {}, '', cases, records, probes))['matched']
            r = propose(raw, TOOL, root/'proposals/matched', ledger,
                        lambda value: validate_new_population(value, v), transport=transport)
            self.assertEqual(r['status'], 'invalid_proposal')
            proof = audit(root, limits=limits, owner='test_refinement')
            self.assertEqual(proof['known_tokens'], 30)
            self.assertEqual(len(calls), 1)
            self.assertFalse((root/'proposals/matched/submission.json').exists())


if __name__ == '__main__':
    unittest.main()
