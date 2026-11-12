import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import write_new
from repro.skill_group_continual_v2.learning import (ORDERS, ORIGINAL, prefix, acceptance, deployment,
                                                validate_update, make_view, FIXED_STRUCTURE)
from tests.test_skill_group_search import row
from repro.skill_group_continual.budget import ContinualBudget
from concurrent.futures import ThreadPoolExecutor


class ContinualTests(unittest.TestCase):
    def test_five_digit_rollout_slot_keeps_immutable_settlement(self):
        with TemporaryDirectory() as directory:
            ledger = ContinualBudget(Path(directory)/'budget', {'rollout': 11200, 'model_call': 0}, owner='wide', create=True)
            ledger._next['rollout'] = 10000  # Boundary fixture without ten thousand unrelated files.
            claim = ledger.claim('rollout', 'a'*64)
            self.assertEqual(claim['id'], 'rollout-10000')
            ledger.settle(claim, status='task_failure', evidence_sha256='b'*64, costs={'steps': 50})
            with self.assertRaises(FileExistsError):
                ledger.settle(claim, status='completed', evidence_sha256='c'*64, costs={'steps': 1})
            self.assertEqual(ledger.summary()['attempts'][0]['receipt']['status'], 'task_failure')

    def test_paid_slots_are_unique_across_threads_and_failed_slots_are_not_reused(self):
        with TemporaryDirectory() as directory:
            ledger = ContinualBudget(Path(directory)/'budget', {'rollout': 8, 'model_call': 0}, owner='test', create=True)
            with ThreadPoolExecutor(max_workers=4) as pool:
                claims = list(pool.map(lambda _: ledger.claim('rollout', 'a'*64), range(8)))
            self.assertEqual(len({c['id'] for c in claims}), 8)
            for c in claims: ledger.settle(c, status='runtime_error', evidence_sha256='b'*64, costs={'steps': None})
            with self.assertRaisesRegex(RuntimeError, 'exhausted'): ledger.claim('rollout', 'a'*64)
            reopened = ContinualBudget(Path(directory)/'budget', {'rollout': 8, 'model_call': 0}, owner='test')
            with self.assertRaisesRegex(RuntimeError, 'exhausted'): reopened.claim('rollout', 'a'*64)
            self.assertEqual(reopened.summary()['unsettled'], 0)

    def test_each_task_occupies_each_arrival_position_once(self):
        for program in range(3, 9):
            positions = [next(stage for stage, batch in enumerate(order) if program in batch) for order in ORDERS]
            self.assertEqual(sorted(positions), [0, 1, 2])
        self.assertEqual(set(prefix(ORDERS[0], 0)), {3, 4})
        self.assertEqual(set(prefix(ORDERS[0], 2)), set(range(3, 9)))

    def test_new_successes_cannot_pay_for_old_task_regression(self):
        before = {'old': row(True), 'new1': row(False), 'new2': row(False)}
        after = {'old': row(False), 'new1': row(True), 'new2': row(True)}
        with patch('repro.skill_group_continual_v2.learning.pair_check'):
            result = acceptance(before, after, ['old'])
        self.assertFalse(result['accepted'])
        self.assertEqual(result['old_regressions'], 1)
        self.assertGreater(result['proposed']['successes'], result['incumbent']['successes'])

    def test_unknown_incumbent_cost_does_not_establish_safe_update(self):
        before, after = {'old': row(True)}, {'old': row(True, 0)}
        before['old']['model_wall_s'] = None
        with patch('repro.skill_group_continual_v2.learning.pair_check'):
            self.assertFalse(acceptance(before, after, ['old'])['accepted'])

    def test_no_change_does_not_count_as_learning(self):
        values = {'old': row(True)}
        with patch('repro.skill_group_continual_v2.learning.pair_check'):
            self.assertFalse(acceptance(values, values, ['old'])['accepted'])

    def test_single_version_projection_removes_inactive_bodies(self):
        candidate = {'id': 'full', 'parents': [], 'rationale': 'fixture', 'structure': FIXED_STRUCTURE,
                     'versions': [{'id': 'a', 'body': 'a'}, {'id': 'b', 'body': 'b'}]}
        record = {'candidate': candidate, 'best_fixed_version': 'b', 'ref': {'source': 'model'}}
        plan = deployment(record, 'single')
        self.assertEqual(plan['candidate']['versions'], [{'id': 'b', 'body': 'b'}])
        self.assertNotEqual(plan['candidate']['id'], 'full')
        self.assertEqual(len(candidate['versions']), 2)
        self.assertEqual(plan['policy'], {'kind': 'fixed', 'version': 'b'})

    def test_multi_version_update_must_retain_current_behavior(self):
        current = {'candidate': {'id': 'before', 'versions': [{'id': 'old'}]}}
        proposed = {'candidates': [{'id': 'after', 'structure': FIXED_STRUCTURE, 'versions': [{'id': 'new'}]}]}
        registry = {'candidate_ids': ['before'], 'version_ids': ['old']}
        with patch('repro.skill_group_continual_v2.learning.validate_population'):
            with self.assertRaisesRegex(ValueError, 'discarded every previous'):
                validate_update(proposed, {}, current, 'joint', registry)
            validate_update(proposed, {}, current, 'single', registry)
            proposed['candidates'][0]['versions'].append({'id': 'retired'})
            with self.assertRaisesRegex(ValueError, 'retired version'):
                validate_update(proposed, {}, current, 'single', {**registry, 'version_ids': ['old', 'retired']})

    def test_future_source_programs_and_test_cases_are_not_model_feedback(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            cases = [{'id': 'seen', 'split': 'development', 'program': 3},
                     {'id': 'future', 'split': 'development', 'program': 5},
                     {'id': 'held', 'split': 'evaluation', 'program': 3}]
            m = {'cases': cases, 'orders': [[[3], [5]]]}
            write_new(out/'api-reference.json', 'public API')
            for program, code in ((3, 'seen_source = 1'), (5, 'future_secret = 2')):
                write_new(out/'parents'/f'{program}.json', {'responses': [{'tool_calls': [
                    {'function': {'name': 'python', 'arguments': json.dumps({'code': code})}}]}]})
            kwargs = {'order_index': 0, 'new_programs': [3], 'branch': 'joint', 'stage': 0, 'rejected': None,
                      'registry': {'candidate_ids': [], 'version_ids': []}, 'chars': 100}
            with patch('repro.skill_group_continual_v2.learning.public_feedback', return_value=[]):
                view = make_view(out, m, cases[:1], {'seen': row()}, ORIGINAL, **kwargs)
                self.assertNotIn('future_secret', json.dumps(view))
                self.assertEqual(len(view['source_programs']), 1)
                with self.assertRaisesRegex(ValueError, 'unregistered development'):
                    make_view(out, m, cases[2:], {'held': row()}, ORIGINAL, **kwargs)
                with self.assertRaisesRegex(ValueError, 'frozen arrival order'):
                    make_view(out, m, cases[:2], {'seen': row(), 'future': row()}, ORIGINAL, **kwargs)


if __name__ == '__main__': unittest.main()
