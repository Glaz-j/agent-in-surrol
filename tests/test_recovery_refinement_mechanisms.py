import copy
import unittest

from repro.recovery_joint.compiler import body_digest
from repro.program_learning.artifacts import ROOT, read, sha, digest
from repro.recovery_refinement.domain import ARMS
from scripts.analyze_recovery_refined_body_prefix import training_diagnostics, validation_diagnostics, suffix_context_changes


BODIES = [{'id': name, 'body': 'return result', 'origin': origin} for name, origin in (
    ('fixed_simple', 'fixed'), ('fixed_historical', 'fixed'), ('matched_0', 'matched'))]


def label(case, point, success, control=False):
    h = body_digest('return result')
    return {'id': f'body-{h}/{case}/{point}/check', 'body_sha256': h,
            'probe_monitor': 'True', 'continuation_policy': 'none',
            'control_success': control, 'probe_success': success, 'value': float(success)-float(control)}


def rows(success=False):
    return {'case': {'valid': True, 'result': {'success': success, 'env_steps': 30, 'public_state_queries': 4}}}


class MechanismTests(unittest.TestCase):
    def test_post_intervention_holding_shift_is_not_erased_by_unchanged_task_outcome(self):
        points = [{'index': i, 'remaining': 30-5*i, 'features': [0., .5, 1., 1., 0., .1, .5, .5, 0.]} for i in range(3)]
        probe = copy.deepcopy(points)
        probe[2]['features'][4] = 1.
        probe[2]['remaining'] -= 2
        shifts = suffix_context_changes(points, probe, 1)
        self.assertEqual(len(shifts), 1)
        self.assertEqual(shifts[0]['changed_context'], {'cached_holding': [0., 1.]})
        self.assertEqual(shifts[0]['probe_remaining'], 18)
        probe[0]['features'][4] = 1.
        with self.assertRaisesRegex(ValueError, 'before intervention'):
            suffix_context_changes(points, probe, 1)

    def test_recorded_late_regrasp_is_local_gain_but_not_a_unique_training_scene(self):
        root = ROOT/'runs/recovery-joint-pilot-v1-20261115'
        if not (root/'results.json').exists():
            self.skipTest('complete initial native pilot fixture unavailable')
        proof = read(ROOT/'results/recovery-joint-pilot-v1-20261115/final-audit.json')
        self.assertTrue(proof['complete_valid'])
        self.assertEqual(proof['terminal_sha256'], sha(root/'results.json'))
        terminal = read(root/'results.json')
        bodies = read(root/'objects.json')['bodies']
        evidence = {}
        for body in bodies:
            name = body['id']
            record = root/'learning'/name/'record.json'
            self.assertEqual(sha(record), terminal['record_sha256'][name])
            evidence[name] = read(root/'learning'/name/'samples.json')
            self.assertEqual(digest(evidence[name]), read(record)['model']['samples_sha256'])
        result = training_diagnostics(bodies, evidence)['generated_1']
        self.assertEqual(len(result['gain_points_not_solved_by_fixed_bodies_at_same_checkpoint']), 1)
        self.assertEqual(len(result['those_scenes_solved_by_a_fixed_body_at_another_checkpoint']), 1)
        self.assertEqual(result['gain_scenes_unsolved_by_any_tested_fixed_single_intervention'], [])

    def test_later_local_rescue_does_not_hide_an_earlier_fixed_rescue(self):
        evidence = {
            'fixed_simple': [label('case', 0, True), label('case', 1, False)],
            'fixed_historical': [label('case', 0, False), label('case', 1, False)],
            'matched_0': [label('case', 0, False), label('case', 1, True)]}
        result = training_diagnostics(BODIES, evidence)['matched_0']
        self.assertEqual(result['gain_points_not_solved_by_fixed_bodies_at_same_checkpoint'], [['case', 1]])
        self.assertEqual(result['those_scenes_solved_by_a_fixed_body_at_another_checkpoint'], ['case'])
        self.assertEqual(result['gain_scenes_unsolved_by_any_tested_fixed_single_intervention'], [])
        evidence['fixed_simple'][0]['probe_success'] = False
        result = training_diagnostics(BODIES, evidence)['matched_0']
        self.assertEqual(result['gain_scenes_unsolved_by_any_tested_fixed_single_intervention'], ['case'])

    def test_missing_checkpoint_or_changed_control_invalidates_training_comparison(self):
        evidence = {b['id']: [label('case', 0, False), label('case', 1, False)] for b in BODIES}
        changed = copy.deepcopy(evidence)
        changed['matched_0'].pop()
        with self.assertRaisesRegex(ValueError, 'coverage'):
            training_diagnostics(BODIES, changed)
        evidence['matched_0'][1]['control_success'] = True
        with self.assertRaisesRegex(ValueError, 'outcome differs'):
            training_diagnostics(BODIES, evidence)

    def test_selected_noop_is_not_counted_as_new_behavior_execution(self):
        matrices = {arm: rows() for arm in ARMS}
        matrices['matched_library'] = rows(True)
        events = {arm: [] for arm in ARMS}
        event = {'case': 'case', 'checkpoint': 0, 'chosen': 'matched_0', 'steps': 0, 'matches': True}
        events['matched_library'] = [event]
        result = validation_diagnostics(matrices, events, BODIES)['matched_library']
        self.assertEqual(result['gains_over_both_fixed_references'], ['case'])
        self.assertEqual(result['selected_zero_step_body_counts'], {'matched_0': 1})
        self.assertEqual(result['gains_cooccurring_with_new_body_execution'], [])
        event['steps'] = 2
        result = validation_diagnostics(matrices, events, BODIES)['matched_library']
        self.assertEqual(result['gains_cooccurring_with_new_body_execution'], ['case'])
        matrices['simple'] = rows(True)
        result = validation_diagnostics(matrices, events, BODIES)['matched_library']
        self.assertEqual(result['gains_over_both_fixed_references'], [])
        self.assertEqual(result['paired']['fixed_library']['gains'], ['case'])

    def test_unknown_physical_cost_or_duplicate_body_event_is_rejected(self):
        matrices = {arm: rows() for arm in ARMS}
        events = {arm: [] for arm in ARMS}
        matrices['simple']['case']['result']['env_steps'] = None
        with self.assertRaisesRegex(ValueError, 'costs required'):
            validation_diagnostics(matrices, events, BODIES)
        matrices['simple'] = rows()
        event = {'case': 'case', 'checkpoint': 0, 'chosen': 'fixed_simple', 'steps': 2, 'matches': True}
        events['simple'] = [event, event]
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            validation_diagnostics(matrices, events, BODIES)


if __name__ == '__main__':
    unittest.main()
