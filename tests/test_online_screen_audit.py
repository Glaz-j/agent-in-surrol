import copy
import unittest

from scripts.audit_online_screen import comparison


class ScreenAuditTests(unittest.TestCase):
    def fixture(self):
        base = {'model_calls': 100, 'tokens': {k: {'known_sum': v, 'unknown_records': 0}
                for k, v in {'input_tokens': 1000, 'output_tokens': 100, 'cached_input_tokens': 800, 'uncached_input_tokens': 200}.items()}}
        low = copy.deepcopy(base)
        low['tokens']['output_tokens']['known_sum'] = 80
        return base, low, [{'environment_loss': False, 'protocol_loss': False}]

    def test_new_failure_blocks_savings_gate(self):
        base, low, pairs = self.fixture()
        self.assertTrue(comparison(base, low, pairs)['gate_passed'])
        for key in ('environment_loss', 'protocol_loss'):
            changed = {**pairs[0], key: True}
            self.assertFalse(comparison(base, low, [changed])['gate_passed'])

    def test_unknown_usage_and_extra_calls_block_output_shortcut(self):
        base, low, pairs = self.fixture()
        low['tokens']['output_tokens']['unknown_records'] = 1
        self.assertFalse(comparison(base, low, pairs)['gate_passed'])
        low['tokens']['output_tokens']['unknown_records'] = 0
        low['model_calls'] = 101
        self.assertFalse(comparison(base, low, pairs)['gate_passed'])

    def test_fewer_tokens_do_not_prove_lower_cached_cost(self):
        base, low, pairs = self.fixture()
        low['tokens']['cached_input_tokens']['known_sum'] = 700
        low['tokens']['uncached_input_tokens']['known_sum'] = 300
        result = comparison(base, low, pairs)
        self.assertTrue(result['gate_passed'])
        self.assertFalse(result['componentwise_cost_nonincrease'])
        self.assertEqual(result['reported_cost_bucket_deltas']['uncached_input_tokens'], 100)


if __name__ == '__main__':
    unittest.main()
