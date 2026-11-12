import math
import unittest

from scripts.analyze_diagnosis_predictions import predictive, score, aggregate


class PredictionScoreTests(unittest.TestCase):
    def test_mixture_uses_supplied_pre_observation_weights(self):
        likelihoods = {'a': {'fail': .9, 'pass': .1}, 'b': {'fail': .1, 'pass': .9}}
        result = predictive({'a': .75, 'b': .25}, likelihoods)
        self.assertAlmostEqual(result['fail'], .7)
        self.assertAlmostEqual(result['pass'], .3)
        self.assertEqual(likelihoods['a']['fail'], .9)

    def test_four_outcome_scores_have_explicit_scale(self):
        result = score(dict.fromkeys(('00', '01', '10', '11'), .25), '01')
        self.assertAlmostEqual(result['negative_log_likelihood'], math.log(4))
        self.assertAlmostEqual(result['brier_sum'], .75)
        self.assertEqual(score({'pass': 1., 'fail': 0.}, 'pass')['brier_sum'], 0)

    def test_impossible_observation_is_not_clipped_or_dropped(self):
        impossible = score({'pass': 1., 'fail': 0.}, 'fail')
        row = {'scores': dict.fromkeys(('updated', 'stage_prior', 'uniform'), impossible)}
        result = aggregate([row])['scores']['updated']
        self.assertIsNone(result['mean_negative_log_likelihood'])
        self.assertEqual(result['infinite_negative_log_likelihood_count'], 1)
        self.assertEqual(result['mean_brier_sum'], 2)

    def test_inconsistent_prediction_alphabets_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'outcome coverage'):
            predictive({'a': .5, 'b': .5}, {'a': {'pass': 1.}, 'b': {'fail': 1.}})
        with self.assertRaisesRegex(ValueError, 'unregistered'):
            score({'pass': 1.}, 'unknown')


if __name__ == '__main__':
    unittest.main()
