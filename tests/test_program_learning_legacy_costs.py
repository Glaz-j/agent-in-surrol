import json
from pathlib import Path
import tempfile
import unittest

from repro.program_learning.artifacts import read, seal
from repro.program_learning.budget import BudgetLedger
from scripts.summarize_program_learning_legacy_costs import historical_ledger


class HistoricalLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)/'budget'
        self.limits = {'model_call': 0, 'rollout': 2}
        self.ledger = BudgetLedger(self.folder, self.limits, owner='fixture', create=True)

    def test_failed_attempt_matches_audited_snapshot(self):
        claim = self.ledger.claim('rollout', '1'*64)
        self.ledger.settle(claim, status='task_failure', evidence_sha256='2'*64, costs={'env_steps': 50})
        expected = self.ledger.summary()
        self.assertEqual(historical_ledger(self.folder, self.limits, 'fixture', expected), expected)

    def test_resealed_changed_cost_still_rejected_against_audited_snapshot(self):
        claim = self.ledger.claim('rollout', '1'*64)
        self.ledger.settle(claim, status='task_failure', evidence_sha256='2'*64, costs={'env_steps': 50})
        expected = self.ledger.summary()
        path = self.folder/(claim['id']+'.receipt.json')
        receipt = read(path)
        receipt.pop('sha256')
        receipt['costs']['env_steps'] = 0
        path.write_text(json.dumps(seal(receipt)), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'audited results'):
            historical_ledger(self.folder, self.limits, 'fixture', expected)

    def test_pending_historical_claim_is_not_closed_cost_evidence(self):
        self.ledger.claim('rollout', '1'*64)
        with self.assertRaisesRegex(ValueError, 'unsettled'):
            historical_ledger(self.folder, self.limits, 'fixture', self.ledger.summary())


if __name__ == '__main__':
    unittest.main()
