import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.report_skill_group_factorial import Audit
from repro.program_learning.artifacts import write_new
from repro.program_learning.proposals import request_bytes
from repro.skill_group_learning.proposal import SYSTEM, TOOL


class GroupAuditTests(unittest.TestCase):
    def audit(self, out):
        a = Audit.__new__(Audit)
        a.out = out
        a.m = {'sha256': 'manifest'}
        a.splits = {'development': []}
        a.auxiliary = set()
        a.models = set()
        a.accounted = set()
        return a

    def test_model_feedback_must_reconstruct_from_development_evidence(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            a = self.audit(out)
            path = out/'search/A/round0'
            write_new(path/'view.json', {'evidence': 'held-out completion leaked here'})
            with patch('scripts.report_skill_group_factorial.feedback_view', return_value={'evidence': 'development only'}):
                with self.assertRaisesRegex(ValueError, 'reconstruction differs'):
                    a.generate({}, {}, 'A', 0, None)

    def test_rejected_model_request_remains_accounted(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            a = self.audit(out)
            path = out/'search/A/round0'
            view = {'evidence': 'development only'}
            write_new(path/'view.json', view)
            raw = request_bytes([{'role': 'system', 'content': SYSTEM},
                                 {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], TOOL)
            (path/'request.planned.json').write_bytes(raw)
            write_new(path/'proposal/claim.json', {'sha256': 'paid_rejection'})
            write_new(path/'proposal/result.json', {'status': 'invalid_proposal'})
            (path/'proposal/request.body.json').write_bytes(raw)
            with patch('scripts.report_skill_group_factorial.feedback_view', return_value=view):
                self.assertEqual(a.generate({}, {}, 'A', 0, None), ([], None))
            self.assertEqual(a.accounted, {'paid_rejection'})
            self.assertEqual(a.models, {'search/A/round0/proposal'})

    def test_terminal_summary_cannot_omit_failed_paid_attempt(self):
        with TemporaryDirectory() as directory:
            a = self.audit(Path(directory))
            a.episodes = a.verified = a.jobs = a.apps = a.matrices = set()
            a.execution = {'model_results': []}
            a.budget = {'attempts': [{'claim': {'sha256': 'failed_paid_attempt'}}]}
            write_new(a.out/'results.json', {'status': 'initial_proposal_rejected'})
            with self.assertRaisesRegex(ValueError, 'unaccounted cost claim'):
                a.finish({'status': 'initial_proposal_rejected'}, False)


if __name__ == '__main__': unittest.main()
