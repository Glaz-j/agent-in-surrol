from collections import Counter
import unittest

from repro.recovery_search.search_design import (discovery_design, proposal_schedule,
    resource_bounds, FEEDBACK_ARMS, RESAMPLING_ARM)


class SearchDesignTests(unittest.TestCase):
    def test_resource_caps_cover_native_probes_and_seed_auxiliary_model_calls(self):
        b = resource_bounds()
        self.assertEqual(b['matched_schedule']['candidate_rollouts_max'], 165)
        self.assertEqual(b['per_search_limits'], {'rollout': 660, 'model_call': 14})
        self.assertEqual(b['shared_initialization_max'], {'rollout': 102, 'model_call': 12})
        self.assertEqual(b['budgeted_resampling']['candidates'], 24)
        self.assertEqual(b['budgeted_resampling']['rollouts_max'], 648)
        for k in ('rollouts_max', 'model_calls_max'):
            self.assertLessEqual(b['budgeted_resampling'][k], b['matched_schedule'][k])

    def test_every_search_has_fresh_calls_and_donor_evidence_precedes_its_use(self):
        plan = proposal_schedule(3)
        counts = Counter((s['repetition'], s['arm']) for s in plan)
        self.assertEqual(len(counts), 18)
        for rep in range(3):
            for arm in FEEDBACK_ARMS: self.assertEqual(counts[rep, arm], 2)
            self.assertEqual(counts[rep, RESAMPLING_ARM], 12)
        done = set()
        for step in plan:
            if step['arm'] == 'mismatched_random' and step['round'] > 0:
                donor = (step['feedback_repetition'], 'matched_random', step['feedback_round'])
                self.assertIn(donor, done)
            done.add((step['repetition'], step['arm'], step['round']))
        self.assertEqual(len(plan), len(done))

    def test_expansion_preserves_all_initial_three_search_steps_and_donors(self):
        initial = proposal_schedule(3)
        expanded = [s for s in proposal_schedule(10) if s['repetition'] < 3]
        self.assertEqual(initial, expanded)

    def test_no_confirmation_claim_or_fake_provider_seed(self):
        design = discovery_design()
        self.assertFalse(design['confirmation_budget_included'])
        self.assertFalse(design['provider_sampling_seed_supported'])
        self.assertFalse(design['mismatch_repetitions_independent'])
        self.assertEqual(design['planned_attempt_upper_bound'], {'rollout': 11946, 'model_call': 258})
        self.assertEqual(design['total_hard_ceiling'], {'rollout': 11982, 'model_call': 264})


if __name__ == '__main__': unittest.main()
