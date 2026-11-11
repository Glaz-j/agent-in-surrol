"""Guard the interpretation of incomplete usage in manuscript cost reporting."""
import unittest

from paper.prepare_confirmation import amortization_text


class AmortizationTextTest(unittest.TestCase):
    def data(self, **changes):
        result=dict(known_tokens=1000,
                    mean_online_minus_fusion_tokens_primary_normal=100,
                    unknown_usage_records=1,
                    known_usage_deployments_equivalent=10,
                    deployment_unknown_usage_episodes=2,
                    break_even_identified=False)
        result.update(changes)
        return result

    def test_unknown_numerator_and_denominator_are_not_bounds(self):
        text=amortization_text(self.data())
        self.assertIn('10.0 attempted deployments', text)
        self.assertIn('1 request(s) with unknown usage', text)
        self.assertIn('2 episode(s) with incomplete usage', text)
        self.assertIn('neither a proven lower nor upper bound', text)
        self.assertIn('not monetary cost or a count of successful deployments', text)
        self.assertNotIn('this identifies a token-accounting break-even', text)

    def test_nonpositive_saving_has_no_ratio(self):
        for saving in (0, -100):
            text=amortization_text(self.data(
                mean_online_minus_fusion_tokens_primary_normal=saving,
                known_usage_deployments_equivalent=None))
            self.assertIn('no positive saving', text)
            self.assertNotIn('Dividing', text)
            self.assertNotIn('None', text)

    def test_complete_positive_usage_has_conditional_token_break_even(self):
        text=amortization_text(self.data(unknown_usage_records=0,
            deployment_unknown_usage_episodes=0, break_even_identified=True))
        self.assertIn('identifies a token-accounting break-even under the measured scene mix', text)
        self.assertIn('whole research screen', text)


if __name__=='__main__':
    unittest.main()
