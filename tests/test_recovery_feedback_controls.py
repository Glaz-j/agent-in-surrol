import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read, seal, write_new
from repro.recovery_search.feedback_controls import (MODES, development_packet,
    donor_repetition, proposal_view, verify_packet, plan_request)


class FeedbackControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
        cls.seed = read(cls.prior/'seed-candidate.json')
        cls.training = read(cls.prior/'training-context.json')
        cls.submission = read(cls.prior/'search/random_search/round0/proposal/submission.json')
        cls.submissions = [{'round': 0, 'submission': cls.submission}]

    def packet(self, *, rep=0, branch='matched_random', rnd=0, feedback=None):
        return seal({'schema': 'recovery-development-feedback-v1', 'scope': 'development',
                     'origin': {'repetition': rep, 'branch': branch, 'completed_round': rnd},
                     'public': {'candidate_feedback': feedback or [{'candidate': 'fixture', 'outcome': 1}]}})

    def view(self, mode, packet=None, **changes):
        args = dict(mode=mode, proposal_round=1, repetition=0, packet=packet)
        args.update(changes)
        return proposal_view(self.training, self.seed, self.submissions, **args)

    def test_outcome_free_views_ignore_score_status_and_record_order(self):
        # The only admitted candidate history is the unfiltered submission.
        enriched = copy.deepcopy(self.submissions)
        enriched[0].update(fitness=1, winning_candidate='first', native_success=True)
        reverse = copy.deepcopy(enriched)
        reverse[0].update(fitness=-100, winning_candidate='second', native_success=False)
        for mode in ('no_feedback', 'static_guidance', 'budgeted_resampling'):
            expected, _ = self.view(mode)
            a, _ = proposal_view(self.training, self.seed, enriched, mode=mode, proposal_round=1, repetition=0)
            b, _ = proposal_view(self.training, self.seed, reverse, mode=mode, proposal_round=1, repetition=0)
            self.assertEqual(a, expected)
            self.assertEqual(b, expected)
            self.assertEqual(a['candidate_feedback'], [])
            self.assertNotIn('native_success', json.dumps(a))
            self.assertEqual(a['used_candidate_ids'], [self.seed['pair']['id']] +
                             [c['pair']['id'] for c in self.submission['candidates']])

    def test_no_feedback_cannot_receive_outcome_packet(self):
        for mode in ('no_feedback', 'static_guidance', 'budgeted_resampling'):
            with self.assertRaisesRegex(ValueError, 'must not receive'):
                self.view(mode, self.packet())

    def test_static_guidance_is_the_only_public_difference_from_resampling(self):
        a, _ = self.view('no_feedback')
        b, _ = self.view('static_guidance')
        self.assertTrue(b.pop('static_guidance'))
        self.assertEqual(a, b)
        c, _ = self.view('budgeted_resampling')
        self.assertEqual(a, c)

    def test_mismatch_preserves_whole_code_trace_outcome_association(self):
        feedback = [{'candidate': {'code': 'donor program'}, 'fixed_score': {'successes': 0},
                     'counterexamples': [{'executed_source': 'donor program', 'native_success': False}]}]
        packet = self.packet(rep=1, feedback=feedback)
        before = copy.deepcopy(packet)
        public, host = self.view('mismatched_random', packet)
        self.assertEqual(public['candidate_feedback'], feedback)
        self.assertEqual(packet, before)
        self.assertTrue(host['mismatch_effective'])
        self.assertEqual(host['feedback_origin']['repetition'], 1)
        self.assertNotIn('mismatched_random', json.dumps(public))
        public['candidate_feedback'][0]['candidate']['code'] = 'mutated copy'
        self.assertEqual(packet, before)

    def test_wrong_donor_future_round_and_holdout_evidence_are_rejected(self):
        for packet in (self.packet(rep=0), self.packet(rep=2), self.packet(rep=1, rnd=1),
                       self.packet(rep=1, branch='matched_active')):
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                self.view('mismatched_random', packet)
        for scope in ('calibration', 'evaluation', 'confirmation'):
            packet = self.packet(rep=1)
            packet.pop('sha256')
            packet['scope'] = scope
            with self.assertRaisesRegex(ValueError, 'non-development'):
                self.view('mismatched_random', seal(packet))

    def test_packet_hash_tampering_is_rejected(self):
        packet = self.packet()
        packet['public']['candidate_feedback'][0]['outcome'] = 999
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            self.view('matched_random', packet)

    def test_first_round_feedback_is_identical_and_has_no_effective_mismatch(self):
        packet = self.packet(rep=None, branch='shared_seed', rnd=-1)
        outputs = []
        for mode in ('matched_random', 'matched_active', 'mismatched_random'):
            view, host = proposal_view(self.training, self.seed, [], mode=mode,
                                      proposal_round=0, repetition=0, packet=packet)
            outputs.append(view)
            self.assertFalse(host['mismatch_effective'])
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(outputs[1], outputs[2])

    def test_donor_schedule_is_fixed_derangement_for_three_and_ten_repetitions(self):
        for size in (3, 10):
            donors = [donor_repetition(i, size) for i in range(size)]
            self.assertEqual(set(donors), set(range(size)))
            self.assertTrue(all(a != b for a, b in enumerate(donors)))
        self.assertEqual([donor_repetition(i, 3) for i in range(3)],
                         [donor_repetition(i, 10) for i in range(3)])
        for rep, size in ((0, 1), (0, 2), (0, 4), (-1, 3), (3, 3), (True, 3)):
            with self.assertRaises(ValueError): donor_repetition(rep, size)

    def test_future_submissions_and_unexpected_context_cannot_leak(self):
        for submissions in ([{'round': 1, 'submission': self.submission}], self.submissions*2):
            with self.assertRaises(ValueError):
                proposal_view(self.training, self.seed, submissions, mode='no_feedback',
                              proposal_round=1, repetition=0)
        context = {**self.training, 'evaluation_scores': {'winner': 100}}
        with self.assertRaisesRegex(ValueError, 'training context'):
            proposal_view(context, self.seed, [], mode='no_feedback', proposal_round=0, repetition=0)

    def test_prompt_does_not_reveal_arm_or_repetition_labels(self):
        packet = self.packet()
        a, _ = self.view('matched_random', packet)
        b, _ = self.view('matched_random', self.packet(rep=2), repetition=2)
        self.assertEqual(a, b)
        for label in MODES:
            self.assertNotIn(label, json.dumps(a))

    def test_packet_includes_rejected_candidate_in_supplied_birth_order(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = ['learning/c0/record.json', 'learning/c1/record.json']
            for i, path in enumerate(paths):
                write_new(root/path, {'status': 'invalid_layout_parity',
                                     'candidate': self.submission['candidates'][i]})
            packet = development_packet(root, paths, repetition=0, branch='matched_random', completed_round=0)
            self.assertEqual([v['candidate'] for v in packet['public']['candidate_feedback']],
                             self.submission['candidates'])
            self.assertEqual(verify_packet(root, packet), packet)
            p = root/paths[0]
            p.write_text(json.dumps({'status': 'invalid_layout_parity', 'candidate': self.seed}))
            with self.assertRaisesRegex(ValueError, 'changed'): verify_packet(root, packet)

    def test_packet_rejects_foreign_and_holdout_paths(self):
        with TemporaryDirectory() as tmp:
            for path in ('../outside.json', 'evaluation/result.json', 'confirmation/result.json',
                         'calibration/result.json', 'learning/../evaluation/result.json'):
                with self.assertRaises(ValueError):
                    development_packet(Path(tmp), [path], repetition=0,
                                       branch='matched_random', completed_round=0)

    def test_real_historical_packet_rebuilds_from_native_feedback(self):
        # Historical fixtures verify the adapter, not new search repetitions.
        paths = ['learning/random_search/'+c['pair']['id']+'/record.json'
                 for c in self.submission['candidates']]
        packet = development_packet(self.prior, paths, repetition=0,
                                    branch='matched_random', completed_round=0)
        self.assertEqual(verify_packet(self.prior, packet), packet)
        self.assertEqual(len(packet['public']['candidate_feedback']), 2)
        self.assertTrue(all(v['counterexamples'] for v in packet['public']['candidate_feedback']))
        self.assertTrue(all(v['paired_action_values'] for v in packet['public']['candidate_feedback']))
        public, _ = self.view('matched_random', packet)
        text = json.dumps(public['candidate_feedback'])
        self.assertNotIn('pair_path', text)
        self.assertNotIn('pair_sha256', text)

    def test_real_request_fits_provider_ceiling_without_inference(self):
        paths = ['learning/random_search/'+c['pair']['id']+'/record.json'
                 for c in self.submission['candidates']]
        planned = plan_request(self.training, self.seed, self.submissions,
            mode='matched_random', proposal_round=1, repetition=0,
            evidence_root=self.prior, record_paths=paths)
        body = json.loads(planned['request'])
        self.assertLessEqual(len(planned['request']), 128000)
        self.assertEqual(json.loads(body['messages'][1]['content']), planned['view'])
        self.assertEqual(planned['host']['feedback_packet_sha256'], planned['packet']['sha256'])
        self.assertEqual(body['model'], 'gpt-6-astra')
        self.assertEqual(body['n'], 1)

    def test_excerpt_ladder_records_rejected_sizes_before_fitting(self):
        def fixture(root, paths, **kwargs):
            return self.packet(feedback=[{'public_feedback': 'x'*(60000*kwargs['examples'])}])
        with patch('repro.recovery_search.feedback_controls.development_packet', side_effect=fixture):
            planned = plan_request(self.training, self.seed, self.submissions,
                mode='matched_random', proposal_round=1, repetition=0,
                evidence_root=Path('fixture'), record_paths=['fixture'])
        attempts = planned['sizing_attempts']
        self.assertGreater(len(attempts), 1)
        self.assertTrue(all(a['request_bytes'] > 128000 for a in attempts[:-1]))
        self.assertLessEqual(attempts[-1]['request_bytes'], 128000)

    def test_unshrinkable_context_fails_without_receiving_feedback(self):
        training = copy.deepcopy(self.training)
        training['api_reference'] = 'x'*150000
        with self.assertRaisesRegex(ValueError, 'before model reservation'):
            plan_request(training, self.seed, self.submissions,
                         mode='no_feedback', proposal_round=1, repetition=0)
        with self.assertRaisesRegex(ValueError, 'cannot access'):
            plan_request(self.training, self.seed, self.submissions,
                         mode='no_feedback', proposal_round=1, repetition=0,
                         evidence_root=self.prior, record_paths=[])


if __name__ == '__main__': unittest.main()
