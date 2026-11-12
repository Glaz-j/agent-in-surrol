"""Adversarial provenance checks beyond agreement among stored hashes."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.report_adaptive_monitor_factorial import Audit, SYSTEM, TOOL, NOOP
from repro.program_learning.artifacts import write_new
from repro.program_learning.proposals import request_bytes
from repro.adaptive_monitor.scenarios import CLEAN, specification


class LearningAuditTests(unittest.TestCase):
    def proposal_fixture(self, root, *, actual_view=None, valid=False, value=None):
        a = Audit.__new__(Audit)
        a.out, a.auxiliary, a.proposals, a.accounted = root, set(), set(), set()
        key = 'search/A/round0/proposal'
        a.models = {key: {'status': 'valid_proposal' if valid else 'invalid_proposal'}}
        view = {'training': {'source_programs': ['public source']}, 'candidate_feedback': []}
        supplied = view if actual_view is None else actual_view
        base = root/'search/A/round0'
        write_new(base/'view.json', supplied)
        raw = request_bytes([{'role': 'system', 'content': SYSTEM},
                             {'role': 'user', 'content': json.dumps(supplied, ensure_ascii=False)}], TOOL)
        (base/'request.planned.json').write_bytes(raw)
        write_new(base/'proposal/result.json', a.models[key])
        write_new(base/'proposal/claim.json', {'sha256': 'physical-request-identity'})
        (base/'proposal/request.body.json').write_bytes(raw)
        if value is not None: write_new(base/'proposal/submission.json', value)
        return a, view

    def test_identical_stored_requests_cannot_hide_foreign_feedback(self):
        with TemporaryDirectory() as d:
            a, view = self.proposal_fixture(Path(d), actual_view={'held_out_outcome': True})
            with patch('scripts.report_adaptive_monitor_factorial.proposal_view', return_value=view):
                with self.assertRaisesRegex(ValueError, 'reconstruction differs'):
                    a.proposal({}, 'A', 0)

    def test_rejected_proposal_keeps_request_and_has_no_generated_candidates(self):
        with TemporaryDirectory() as d:
            a, view = self.proposal_fixture(Path(d))
            with patch('scripts.report_adaptive_monitor_factorial.proposal_view', return_value=view):
                self.assertEqual(a.proposal({}, 'A', 0), ([], None))
            self.assertEqual(a.proposals, {'search/A/round0/proposal'})

    def test_claimed_acceptance_cannot_reuse_an_earlier_candidate_identifier(self):
        pair = copy.deepcopy(NOOP)
        pair['id'] = 'previous_candidate'
        other = copy.deepcopy(pair)
        other['id'] = 'different_candidate'
        value = {'candidates': [
            {'pair': pair, 'layout': {'priority_expression': '0', 'max_new_boundaries': 0}},
            {'pair': other, 'layout': {'priority_expression': 'move', 'max_new_boundaries': 1}}]}
        with TemporaryDirectory() as d:
            a, view = self.proposal_fixture(Path(d), valid=True, value=value)
            with patch('scripts.report_adaptive_monitor_factorial.proposal_view', return_value=view):
                with self.assertRaisesRegex(ValueError, 'ids reused'):
                    a.proposal({'old': {'candidate': {'pair': pair}}}, 'A', 0)

    def test_verified_episode_cannot_be_relabelled_to_another_runtime_policy(self):
        with TemporaryDirectory() as d:
            a = Audit.__new__(Audit)
            a.out, a.m = Path(d), {'model_timeout_s': 75}
            a.jobs, a.episodes, a.online_models, a.models, a.accounted = set(), set(), set(), {}, set()
            c = {'id': 'case', 'seed': 1300, 'parameters': CLEAN}
            program = {'task': 'NeedlePick', 'max_episode_steps': 50}
            spec = specification(CLEAN, 'NeedlePick', 50)
            rel = 'probe/case'
            a.verified = {rel: {'valid': False}}
            write_new(a.out/'probe/case-job.json', {'program': program, 'policy': {'kind': 'fixed'},
                'scenario_parameters': CLEAN, 'case': {'id': rel, 'seed': 1300, 'condition': spec['condition']},
                'model_timeout_s': 75, 'claim': {'sha256': 'physical-identity'}})
            with self.assertRaisesRegex(ValueError, 'candidate/policy/scenario differs'):
                a.episode(c, 'probe', program, None)

    def test_checkpoint_cannot_hide_paid_failures_or_claim_future_attempts(self):
        a = Audit.__new__(Audit)
        failure = {'claim': {'sha256': 'failed', 'kind': 'rollout'}, 'receipt': {'status': 'task_failure'}}
        model = {'claim': {'sha256': 'model', 'kind': 'model_call'}, 'receipt': {'status': 'invalid_proposal'}}
        future = {'claim': {'sha256': 'later', 'kind': 'rollout'}, 'receipt': {'status': 'completed'}}
        a.terminal_budget = {'owner': 'study', 'limits': {'rollout': 9, 'model_call': 2}, 'attempts': [failure, model, future]}
        a.accounted = {'failed', 'model'}
        b = a.checkpoint_budget()
        self.assertEqual(b['attempts'], [failure, model])
        self.assertEqual(b['consumed'], {'rollout': 1, 'model_call': 1})
        a.accounted.add('unpaid')
        with self.assertRaisesRegex(ValueError, 'uncharged'): a.checkpoint_budget()


if __name__ == '__main__': unittest.main()
