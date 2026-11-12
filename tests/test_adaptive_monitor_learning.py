import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from repro.adaptive_monitor.scenarios import CLEAN, STRONG, MIXED, specification
from repro.adaptive_monitor.acquisition import choose
from repro.adaptive_monitor.evidence import pair_value, silent_failure, alarms
from repro.adaptive_monitor.selection import select
from repro.program_learning.artifacts import write_new
from scripts.run_adaptive_monitor_factorial import proposal_view


class AdaptiveLearningTests(unittest.TestCase):
    def test_public_domain_extension_never_translates_unreviewed_fixtures(self):
        self.assertIsNone(specification(CLEAN, 'ActiveTrack', 500)['attenuation'])
        self.assertIsNotNone(specification(STRONG, 'NeedleRegrasp', 50)['attenuation'])
        for task, params in (('ActiveTrack', STRONG), ('GauzeRetrieve', MIXED)):
            with self.assertRaises(ValueError): specification(params, task, 500 if task == 'ActiveTrack' else 50)

    def test_model_and_observation_cost_changes_active_acquisition(self):
        candidates = [{'id': str(i), 'features': [x, 0, 0, 0, 0]} for i, x in enumerate((-1., 1., -.9, .9))]
        history = [{'candidate': '0', 'valid': True, 'score': 2., 'cost': 50.},
                   {'candidate': '1', 'valid': True, 'score': 2., 'cost': 200.}]
        self.assertEqual(choose(candidates, history, mode='adaptive', random_seed=1, horizon=50)['selected'], '2')
        history[0]['cost'], history[1]['cost'] = 200., 50.
        self.assertEqual(choose(candidates, history, mode='adaptive', random_seed=1, horizon=50)['selected'], '3')

    def test_counterexample_cost_includes_model_attempt_and_query_cost(self):
        row = {'valid': True, 'result': {'success': False, 'env_steps': 20, 'public_state_queries': 2,
               'model_tokens': 1000, 'unknown_model_costs': 0}, 'model_wall_s': 10.}
        ev = {'raised_alarms': 0, 'requested_escalations': 0, 'unknown_monitor_results': 0,
              'repair_invocations': 0, 'model_attempts': 1}
        value = pair_value(row, row, ev)
        self.assertTrue(value['silent_failure'])
        self.assertEqual(value['cost'], 52.)
        bad = copy.deepcopy(row)
        bad['result']['unknown_model_costs'] = 1
        self.assertFalse(pair_value(row, bad, ev)['valid'])

    def test_attempted_escalation_is_response_not_task_success(self):
        row = {'valid': True, 'result': {'success': False}}
        ev = {'raised_alarms': 0, 'requested_escalations': 1, 'unknown_monitor_results': 0}
        self.assertFalse(silent_failure(row, ev))
        self.assertFalse(row['result']['success'])
        ev.update(requested_escalations=0, unknown_monitor_results=1)
        self.assertIsNone(silent_failure(row, ev))

    def test_unknown_silence_cannot_win_risk_constrained_selection(self):
        scores = {'safe': {'eligible': True, 'successes': 5, 'regressions': 0, 'utility': 3.},
                  'unknown': {'eligible': True, 'successes': 5, 'regressions': 0, 'utility': 4.}}
        risks = {'safe': {'unknown': 0, 'silent_failures': 1}, 'unknown': {'unknown': 1, 'silent_failures': 0}}
        self.assertEqual(select(scores, risks), 'safe')

    def test_online_model_event_and_monitor_alarm_have_separate_semantics(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            write_new(p/'allocation-summary.json', {'interventions': {'check': 0, 'repair': 0, 'refresh': 0, 'model': 1}, 'model_calls': 1})
            write_new(p/'native_runtime/messages.json', [
                {'role': 'assistant', 'tool_calls': [{'id': 'x', 'function': {'name': 'python',
                 'arguments': json.dumps({'code': 'def ev_model_repair():\n    pass'})}}]},
                {'role': 'tool', 'tool_call_id': 'x', 'content': json.dumps({'stdout': 'EVOLUTION_INTERVENTION {"action":"model","steps":2}'})}])
            e = alarms(p)
            self.assertEqual(e['raised_alarms'], 0)
            self.assertEqual(e['requested_escalations'], 1)

    def test_A_model_view_is_invariant_to_B_models_and_scores(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            write_new(p/'manifest.json', {'development_seed': 1300})
            write_new(p/'training-context.json', {'source_programs': ['public code']})
            write_new(p/'histories.json', {})
            write_new(p/'samples.json', [])
            record = {'status': 'valid_candidate', 'pid': 'seed', 'candidate': {'pair': {'id': 'seed'}},
                      'histories_path': 'histories.json', 'samples_path': 'samples.json',
                      'fixed_score': {'successes': 1, 'utility': .5}, 'fixed_risk': {'silent_failures': 1},
                      'aux_score': {'successes': 2, 'utility': 1.}, 'aux_risk': {'silent_failures': 0}, 'model': {'private_B': 1}}
            before = proposal_view(p, {'seed': record}, 'A', 1, examples=1, chars=1200)
            joint = proposal_view(p, {'seed': record}, 'joint', 1, examples=1, chars=1200)
            record.update(aux_score={'successes': 0, 'utility': -9.}, aux_risk={'silent_failures': 5}, model={'private_B': 999})
            self.assertEqual(before, proposal_view(p, {'seed': record}, 'A', 1, examples=1, chars=1200))
            self.assertNotEqual(joint, proposal_view(p, {'seed': record}, 'joint', 1, examples=1, chars=1200))


if __name__ == '__main__': unittest.main()
