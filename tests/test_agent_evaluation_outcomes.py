"""Counterexamples drawn from retained development failures and sealed records."""
import copy
import io
import json
from pathlib import Path
import tarfile
import unittest

from scripts.index_agent_evaluation_outcomes import execution_events, read_sealed, stopping_condition

ROOT = Path(__file__).resolve().parents[1]


class OutcomeTests(unittest.TestCase):
    def development(self, case):
        with tarfile.open(ROOT / 'results/agent-evaluation-development-v2-20261117/evidence.tar.gz', 'r:gz') as archive:
            matches = [n for n in archive.getnames() if n.endswith(case + '/episode/result.json')]
            self.assertEqual(len(matches), 1)
            prefix = matches[0][:-len('result.json')]
            result = json.load(archive.extractfile(matches[0]))
            states = json.load(archive.extractfile(prefix + 'final_state.json'))
            card = json.load(archive.extractfile(prefix + 'card.json'))
        row = {'status':result['status'], 'native_success':result['success'],
               'infrastructure_failure':False, 'provider_error_records':0,
               'usage':result['accounting']['usage'], 'process':{'exit_code':0,'timed_out':False}}
        return row, result, states, card

    def test_completed_protocol_is_not_native_success(self):
        row, result, states, card = self.development('NeedleRegrasp_s0_cap_high')
        category, signals = stopping_condition(row, result, states, card)
        self.assertEqual(category, 'task_incomplete_at_return')
        self.assertTrue(signals['protocol_reports_completed'])
        self.assertFalse(signals['native_success'])
        self.assertFalse(signals['horizon_exhausted'])

    def test_horizon_failure_is_retained_after_final_response(self):
        row, result, states, card = self.development('BiPegTransfer_s0_codeact_high')
        category, signals = stopping_condition(row, result, states, card)
        self.assertEqual(category, 'environment_horizon')
        self.assertTrue(signals['protocol_reports_completed'])
        self.assertTrue(signals['horizon_exhausted'])

    def test_success_and_infrastructure_flags_can_coexist(self):
        row, result, states, card = self.development('NeedleRegrasp_s0_cap_high')
        row['native_success'] = True
        row['infrastructure_failure'] = True
        result['provider_failed'] = True
        category, signals = stopping_condition(row, result, states, card)
        self.assertEqual(category, 'native_success')
        self.assertTrue(signals['provider_failure'])
        events = execution_events([{'ok':False,'index':2,'elapsed_s':.1}, {'ok':True,'index':3,'elapsed_s':.2}], [])
        self.assertEqual(events['tool_turn_error_indices'], [2])
        self.assertEqual(events['unsuccessful_tool_turns'], 1)
        self.assertIsNone(execution_events(None, None)['unsuccessful_tool_turns'])

    def test_timeout_and_missing_verdict_are_not_invented_native_failure(self):
        row, result, states, card = self.development('NeedleRegrasp_s0_cap_high')
        row['native_success'] = None
        row['process']['timed_out'] = True
        category, signals = stopping_condition(row, None, None, None)
        self.assertEqual(category, 'watchdog_timeout')
        self.assertIsNone(signals['native_success'])
        self.assertTrue(signals['missing_result'])

    def test_altered_archive_member_cannot_be_used_as_evidence(self):
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w') as writer:
            info = tarfile.TarInfo('case/final_state.json')
            raw = b'[]'
            info.size = len(raw)
            writer.addfile(info, io.BytesIO(raw))
        buffer.seek(0)
        with tarfile.open(fileobj=buffer) as reader:
            with self.assertRaisesRegex(ValueError, 'digest differs'):
                read_sealed(reader, 'case/', 'final_state.json', {'final_state.json':'0'*64})


if __name__ == '__main__':
    unittest.main()
