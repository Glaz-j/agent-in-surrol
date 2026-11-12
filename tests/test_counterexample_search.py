import copy
import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from repro.counterexample_search.domain import pool, specification
from repro.counterexample_search.acquisition import choose, select_confirmation
from repro.counterexample_search.evidence import intervention_events, paired_evidence
from repro.program_learning.artifacts import write_new


class CounterexampleTests(unittest.TestCase):
    def test_domain_unique_physical_scenarios_and_bounds(self):
        for task in ('NeedlePick', 'PegTransfer', 'BiPegTransfer'):
            candidates = pool(task, 50)
            self.assertGreater(len(candidates), 40)
            self.assertEqual(len({c['id'] for c in candidates}), len(candidates))
            self.assertIsNone(candidates[0]['specification']['attenuation'])
            for c in candidates:
                self.assertEqual(c['specification'], specification(c['parameters'], task, 50))
        p = candidates[0]['parameters']
        for altered in ({**p, 'dx': .007}, {**p, 'dy': float('nan')},
                        {**p, 'start': 45, 'duration': 12}, {**p, 'gain': -.1}):
            with self.assertRaises(ValueError): specification(altered, 'NeedlePick', 50)
        with self.assertRaises(ValueError): specification(p, 'ActiveTrack', 500)

    def test_changed_evidence_changes_active_choice_but_not_random_choice(self):
        candidates = [{'id': str(i), 'features': [x, 0, 0, 0, 0]} for i, x in enumerate((-1., 1., -.9, .9))]
        history = [{'candidate': '0', 'valid': True, 'score': 4., 'cost': 40},
                   {'candidate': '1', 'valid': True, 'score': 0., 'cost': 40}]
        a = choose(candidates, history, mode='adaptive', random_seed=17, horizon=50)
        flipped = copy.deepcopy(history)
        flipped[0]['score'], flipped[1]['score'] = 0., 4.
        b = choose(candidates, flipped, mode='adaptive', random_seed=17, horizon=50)
        self.assertEqual((a['selected'], b['selected']), ('2', '3'))
        self.assertEqual(choose(candidates, history, mode='random', random_seed=17, horizon=50)['selected'],
                         choose(candidates, flipped, mode='random', random_seed=17, horizon=50)['selected'])

    def test_invalid_trials_stay_excluded_and_do_not_become_successful_evidence(self):
        candidates = pool('NeedlePick', 50)
        h = [{'candidate': candidates[0]['id'], 'valid': False, 'score': None, 'cost': None}]
        d = choose(candidates, h, mode='adaptive', random_seed=0, horizon=50)
        self.assertNotEqual(d['selected'], candidates[0]['id'])
        self.assertTrue(all(r['support'] == 0 for r in d['ranking']))
        self.assertEqual(select_confirmation(h), [])

    def test_check_without_alarm_does_not_count_as_detection(self):
        row = lambda success: {'valid': True, 'result': {'success': success, 'env_steps': 20, 'public_state_queries': 2}}
        quiet = [{'action': 'check', 'fired': False, 'repair_invoked': False, 'steps': 0}]
        ev = paired_evidence(row(False), row(False), quiet)
        self.assertTrue(ev['missed_failure'])
        self.assertEqual(ev['alarms'], 0)
        loud = [{'action': 'check', 'fired': True, 'repair_invoked': True, 'steps': 3}]
        ev = paired_evidence(row(True), row(False), loud)
        self.assertTrue(ev['harmful_intervention'])
        self.assertFalse(ev['missed_failure'])
        ev = paired_evidence(row(True), row(True), loud)
        self.assertTrue(ev['unnecessary_repair_for_completion'])
        self.assertNotIn('false_positive', ev)

    def test_missing_native_monitor_output_is_rejected(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            write_new(p/'native_runtime/messages.json', [{'role': 'tool', 'content': '{"stdout":""}'}])
            write_new(p/'allocation-summary.json', {'interventions': {'check': 1, 'refresh': 0, 'repair': 0}})
            with self.assertRaises(ValueError): intervention_events(p)

    def test_legal_terminal_without_alarm_output_is_unknown_not_missed(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            write_new(p/'native_runtime/messages.json', [
                {'role': 'assistant', 'tool_calls': [{'id': 'test', 'function': {'name': 'python',
                 'arguments': json.dumps({'code': "ev_intervene('check')"})}}]},
                {'role': 'tool', 'tool_call_id': 'test', 'content': json.dumps({'episode_finished': 'truncated'})}])
            write_new(p/'allocation-summary.json', {'interventions': {'check': 1, 'refresh': 0, 'repair': 0}})
            events = intervention_events(p)
            row = {'valid': True, 'result': {'success': False, 'env_steps': 50, 'public_state_queries': 2}}
            ev = paired_evidence(row, row, events)
            self.assertFalse(ev['valid'])
            self.assertEqual(ev['cost'], 100)
            self.assertNotIn('missed_failure', ev)


if __name__ == '__main__': unittest.main()
