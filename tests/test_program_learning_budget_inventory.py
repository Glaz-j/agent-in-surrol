import json
from pathlib import Path
import tempfile
import unittest

from repro.program_learning.artifacts import read, seal, write_new
from repro.program_learning.budget import BudgetLedger
from scripts.summarize_program_learning_budgets import collect


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def study(self, name='one'):
        out = self.root/'runs'/name
        limits = {'rollout': 4, 'model_call': 3}
        write_new(out/'manifest.json', seal({'schema': 'test', 'limits': limits, 'budget_owner': 'fixture'}))
        ledger = BudgetLedger(out/'budget', limits, owner='fixture', create=True)
        return out, ledger

    def test_failed_unknown_and_pending_attempts_remain_in_accounting(self):
        out, ledger = self.study()
        model = ledger.claim('model_call', '1'*64)
        ledger.settle(model, status='provider_error', evidence_sha256='2'*64,
                      costs={'tokens': None, 'wall_s': 75., 'http_attempts': 1})
        native = ledger.claim('rollout', '3'*64)
        ledger.settle(native, status='task_failure', evidence_sha256='4'*64,
                      costs={'env_steps': 50, 'public_state_queries': 7})
        ledger.claim('model_call', '5'*64)
        result = collect([out], root=self.root)['summary']
        self.assertEqual(result['model_call']['reserved_attempts'], 2)
        self.assertEqual(result['model_call']['settled_attempts'], 1)
        self.assertEqual(result['model_call']['pending_attempts'], 1)
        self.assertEqual(result['model_call']['dispositions'], {'provider_error': 1, 'pending': 1})
        self.assertEqual(result['model_call']['costs']['tokens'],
                         {'known_sum': 0, 'known_attempts': 0, 'unknown_attempts': 2})
        self.assertEqual(result['rollout']['costs']['env_steps']['known_sum'], 50)
        self.assertEqual(result['rollout']['costs']['episode_wall_s_including_model_wait']['unknown_attempts'], 1)

    def test_duplicate_paths_rejected_but_distinct_identical_reruns_count_twice(self):
        one, first = self.study('one')
        two, second = self.study('two')
        for ledger in (first, second):
            claim = ledger.claim('model_call', '1'*64)
            ledger.settle(claim, status='invalid_proposal', evidence_sha256='2'*64,
                          costs={'tokens': 123, 'http_attempts': 1, 'wall_s': 1})
        with self.assertRaisesRegex(ValueError, 'unique'):
            collect([one, one/'.'], root=self.root)
        result = collect([one, two], root=self.root)['summary']['model_call']
        self.assertEqual(result['settled_attempts'], 2)
        self.assertEqual(result['costs']['tokens']['known_sum'], 246)

    def test_foreign_owner_rejected_even_after_resealing(self):
        out, ledger = self.study()
        claim = ledger.claim('rollout', '1'*64)
        path = out/'budget'/(claim['id']+'.claim.json')
        value = read(path)
        value.pop('sha256')
        value['owner'] = 'other'
        path.write_text(json.dumps(seal(value)), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'foreign'):
            collect([out], root=self.root)

    def test_tampered_receipt_rejected(self):
        out, ledger = self.study()
        claim = ledger.claim('model_call', '1'*64)
        ledger.settle(claim, status='completed', evidence_sha256='2'*64, costs={'tokens': 123})
        path = out/'budget'/(claim['id']+'.receipt.json')
        value = read(path)
        value['costs']['tokens'] = 0
        path.write_text(json.dumps(value), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'digest'):
            collect([out], root=self.root)

    def test_orphan_receipt_rejected(self):
        out, ledger = self.study()
        claim = ledger.claim('rollout', '1'*64)
        ledger.settle(claim, status='completed', evidence_sha256='2'*64, costs={'env_steps': 1})
        (out/'budget'/(claim['id']+'.claim.json')).unlink()
        with self.assertRaisesRegex(ValueError, 'orphan'):
            collect([out], root=self.root)

    def test_manifest_budget_mismatch_rejected(self):
        out, _ = self.study()
        path = out/'manifest.json'
        value = read(path)
        value.pop('sha256')
        value['limits']['rollout'] = 100
        path.write_text(json.dumps(seal(value)), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'frozen manifest'):
            collect([out], root=self.root)

    def test_missing_slot_rejected(self):
        out, ledger = self.study()
        first = ledger.claim('rollout', '1'*64)
        ledger.claim('rollout', '2'*64)
        (out/'budget'/(first['id']+'.claim.json')).unlink()
        with self.assertRaisesRegex(ValueError, 'missing or repeated'):
            collect([out], root=self.root)

    def test_empty_or_outside_scope_rejected(self):
        with self.assertRaisesRegex(ValueError, 'nonempty'):
            collect([], root=self.root)
        with self.assertRaisesRegex(ValueError, 'direct run directories'):
            collect([self.root/'outside'], root=self.root)

    def test_legacy_pilot_budgets_use_explicit_schema_and_owner_mapping(self):
        for schema, owner in [('operator-learning-pilot-v1', 'operator_learning'),
                              ('monitor-learning-pilot-v1', 'monitor_learning')]:
            out = self.root/'runs'/schema
            write_new(out/'manifest.json', seal({'schema': schema, 'max_rollouts': 5, 'model_calls': 2}))
            ledger = BudgetLedger(out/'budget', {'rollout': 5, 'model_call': 2}, owner=owner, create=True)
            ledger.claim('rollout', '1'*64)
            self.assertEqual(collect([out], root=self.root)['summary']['rollout']['pending_attempts'], 1)


if __name__ == '__main__':
    unittest.main()
