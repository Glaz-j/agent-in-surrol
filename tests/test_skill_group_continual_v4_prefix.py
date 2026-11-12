from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from scripts.audit_skill_group_continual_v4_prefix import PrefixAudit, Pending, ORDERS, BRANCHES


class ContinualPrefixTests(unittest.TestCase):
    def test_unverified_new_execution_and_proposal_are_pending(self):
        audit = PrefixAudit.__new__(PrefixAudit)
        audit.verified = {}; audit.verified_models = set()
        with self.assertRaises(Pending): audit.episode({'id': 'new'}, 'development/x', {})
        with self.assertRaises(Pending): audit.proposal(label='order0/joint/stage1')

    def test_partially_written_checkpoint_is_not_reconstructed(self):
        with TemporaryDirectory() as directory:
            audit = PrefixAudit.__new__(PrefixAudit); audit.out = Path(directory)
            path = audit.out/'stages/order0/joint/stage0/checkpoint.json'
            path.parent.mkdir(parents=True); path.write_text('{"result":', encoding='utf-8')
            with self.assertRaisesRegex(Pending, 'still being written'):
                audit.stage(label='order0/joint/stage0')

    def test_verified_prefix_never_claims_complete_continual_evaluation(self):
        with TemporaryDirectory() as directory:
            audit = PrefixAudit.__new__(PrefixAudit); audit.out = Path(directory)
            audit.m = {'sha256': 'fixture', 'orders': [[list(batch) for batch in order] for order in ORDERS], 'branches': list(BRANCHES)}
            audit.splits = {'development': [], 'calibration': [], 'evaluation': []}
            audit.execution = {}; audit.episodes = set(); audit.models = set()
            audit.stage_records = []; audit.records = []
            with patch.object(audit, 'matrix', return_value=({}, {})), patch.object(audit, 'stage', side_effect=Pending('waiting')):
                result = audit.run()
            self.assertTrue(result['audit_valid'])
            self.assertFalse(result['continual_complete'])
            self.assertFalse(result['evaluation_plan_verified'])
            self.assertEqual(result['completed_checkpoints_reconstructed'], 0)


if __name__ == '__main__': unittest.main()
