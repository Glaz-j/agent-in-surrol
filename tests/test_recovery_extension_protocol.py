"""Synthetic orchestration tests; fixtures do not represent native results."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import read, write_new, sha, seal
from repro.recovery_refinement.domain import ARMS
from repro.recovery_refinement.gate import decide
from scripts import run_recovery_refined_body_extension as runner
from scripts.report_recovery_refined_body_extension import summarize


def fixture(root, eligible=False):
    prefix, audit_path = root/'prefix', root/'audit.json'
    manifest = {'sha256': 'a'*64, 'gate_step_reduction': .1}
    names = [f'case-{i}' for i in range(12)]
    matrices = {arm: {cid: {'valid': True, 'result': {'success': False, 'env_steps': 30, 'public_state_queries': 4}}
                      for cid in names} for arm in ARMS}
    events = {arm: [] for arm in ARMS}
    if eligible:
        matrices['matched_library'][names[0]]['result']['success'] = True
        events['matched_library'] = [{'case': names[0], 'checkpoint': 1, 'chosen': 'new_m', 'steps': 2, 'matches': True}]
    for arm, rows in matrices.items():
        write_new(prefix/'matrices/gate'/f'{arm}.json', rows)
    write_new(prefix/'objects.json', {'bodies': [{'id': 'new_m', 'origin': 'matched'}, {'id': 'new_n', 'origin': 'no_new_feedback'}]})
    write_new(prefix/'gate-plan.json', seal({'specs': {arm: {'arm': arm} for arm in ARMS}}))
    write_new(prefix/'results.json', {'manifest_sha256': manifest['sha256'],
        'gate_matrices': {arm: sha(prefix/'matrices/gate'/f'{arm}.json') for arm in ARMS},
        'gate_plan_sha256': sha(prefix/'gate-plan.json')})
    decisions = {arm: decide(matrices[arm], {a: matrices[a] for a in ('simple', 'fixed_library')},
                            events[arm], [bid], training_valid=True)
                 for arm, bid in (('matched_library', 'new_m'), ('no_new_feedback_library', 'new_n'))}
    write_new(audit_path, {'schema': 'recovery-refined-body-prefix-audit-v1', 'audit_valid': True, 'complete_valid': True,
        'terminal_sha256': sha(prefix/'results.json'), 'manifest_sha256': manifest['sha256'],
        'auditor_sha256': sha(runner.ROOT/'scripts/report_recovery_refined_body_prefix.py'),
        'body_events': events, 'expansion_decisions': decisions, 'expand_both_feedback_arms': eligible})
    return prefix, audit_path, manifest, events


class ExtensionProtocolTests(unittest.TestCase):
    def test_negative_gate_stops_before_preparation_and_paid_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            prefix, audit_path, manifest, events = fixture(root)
            with patch.object(runner, 'verify_prefix', return_value=manifest), \
                 patch.object(runner.domain, 'body_events', side_effect=lambda out, rows, spec: events[spec['arm']]), \
                 patch.object(runner.engine, 'collect_body') as collect, patch.object(runner, 'published') as published:
                with self.assertRaisesRegex(ValueError, 'gate closed'):
                    runner.prepare(root/'extension', prefix, audit_path)
                self.assertFalse((root/'extension').exists())
                collect.assert_not_called()
                published.assert_not_called()

    def test_positive_gate_is_recomputed_instead_of_trusting_the_summary_flag(self):
        with tempfile.TemporaryDirectory() as temp:
            prefix, audit_path, manifest, events = fixture(Path(temp), eligible=True)
            with patch.object(runner, 'verify_prefix', return_value=manifest), \
                 patch.object(runner.domain, 'body_events', side_effect=lambda out, rows, spec: events[spec['arm']]):
                _, proof = runner.admission(prefix, audit_path)
                self.assertTrue(proof['expand_both_feedback_arms'])
                proof['expand_both_feedback_arms'] = False
                audit_path.write_text(__import__('json').dumps(proof))
                with self.assertRaisesRegex(ValueError, 'decision reconstruction'):
                    runner.admission(prefix, audit_path)

    def test_final_normal_denominator_and_invalid_attempts_remain_visible(self):
        cases = [{'id': f'{group}-{i}', 'condition_group': group}
                 for group, count in (('clean', 100), ('strong', 60), ('additional', 60)) for i in range(count)]
        rows = {c['id']: {'valid': True, 'result': {'success': True, 'env_steps': 20, 'public_state_queries': 3}} for c in cases}
        matrices = {arm: copy.deepcopy(rows) for arm in ARMS}
        matrices['matched_library']['clean-0'] = {'valid': False, 'result': None}
        report = summarize(matrices, cases)['matched_library']
        self.assertEqual(report['clean']['cases'], 100)
        self.assertEqual(report['clean']['successes'], 99)
        self.assertEqual(report['clean']['valid_cases'], 99)
        self.assertEqual(report['clean']['unknown_cost_cases'], 1)
        self.assertEqual(report['clean']['paired']['simple']['valid_pairs'], 99)
        self.assertEqual(report['strong']['cases'], 60)
        self.assertEqual(report['additional']['cases'], 60)
        matrices['matched_library'].pop('clean-0')
        with self.assertRaisesRegex(ValueError, 'denominator'):
            summarize(matrices, cases)


if __name__ == '__main__':
    unittest.main()
