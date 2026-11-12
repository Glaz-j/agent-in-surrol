import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.report_skill_group_continual_v2 import Audit
from repro.program_learning.artifacts import write_new


class ContinualAuditTests(unittest.TestCase):
    def fixture(self):
        audit = Audit.__new__(Audit)
        audit.m = {'limits': {'rollout': 3, 'model_call': 1}}
        audit.accounted = set()
        audit.budget = {'consumed': {'rollout': 3, 'model_call': 1}, 'unsettled': 0, 'attempts': [
            {'claim': {'sha256': 'r0', 'kind': 'rollout', 'slot': 0}, 'receipt': {'status': 'runtime_error'}},
            {'claim': {'sha256': 'r1', 'kind': 'rollout', 'slot': 1}, 'receipt': {'status': 'completed'}},
            {'claim': {'sha256': 'm0', 'kind': 'model_call', 'slot': 0}, 'receipt': {'status': 'invalid_proposal'}},
        ]}
        return audit

    def test_checkpoint_cannot_skip_failed_trial_before_later_success(self):
        audit = self.fixture(); audit.accounted = {'r1'}
        with self.assertRaisesRegex(ValueError, 'chronological paid prefix'): audit.paid_prefix()

    def test_checkpoint_keeps_failed_and_rejected_costs_without_future_trials(self):
        audit = self.fixture(); audit.accounted = {'r0', 'm0'}
        result = audit.paid_prefix()
        self.assertEqual(result['consumed'], {'rollout': 1, 'model_call': 1})
        self.assertEqual([r['receipt']['status'] for r in result['attempts']], ['runtime_error', 'invalid_proposal'])

    def test_future_task_view_is_rejected_before_request_can_be_accepted(self):
        with TemporaryDirectory() as directory:
            audit = self.fixture(); audit.out = Path(directory); audit.auxiliary = set()
            write_new(audit.out/'search/order0/joint/stage0/view.json', {'source_programs': ['future task']})
            with patch('scripts.report_skill_group_continual_v2.make_view', return_value={'source_programs': ['seen prefix']}):
                with self.assertRaisesRegex(ValueError, 'reconstruction differs'):
                    audit.proposal([], {}, {}, order_index=0, new_programs=[3, 4], branch='joint',
                        stage=0, label='order0/joint/stage0', rejected=None, registry={})


if __name__ == '__main__': unittest.main()
