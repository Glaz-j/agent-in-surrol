import copy
import unittest

from scripts.analyze_fresh_source_screen import divergence, first_difference


class FirstDivergence(unittest.TestCase):
    def episode(self):
        return {'actions': [{'step': 0, 'action': 0}, {'step': 1, 'action': 1}],
                'events': [{'statement': 4, 'step': 1,
                            'snapshot': {'before': {'target': [0, 0, 0]}, 'fresh': {'target': [1, 0, 0]},
                                         'after': {'target': [0, 0, 0]}, 'selected_roots': []}}]}

    def test_changed_write_with_equal_prefix(self):
        a = self.episode(); b = copy.deepcopy(a)
        b['events'][0]['snapshot']['after']['target'] = [1, 0, 0]
        b['events'][0]['snapshot']['selected_roots'] = ['target']
        result = divergence(a, b)
        self.assertTrue(result['same_before_and_fresh'])
        self.assertTrue(result['same_physical_prefix'])
        self.assertEqual(result['changed_roots'], ['target'])
        b['actions'][0]['action'] = 9
        self.assertFalse(divergence(a, b)['same_physical_prefix'])

    def test_different_clock_cannot_be_same_prefix(self):
        a = self.episode(); b = copy.deepcopy(a)
        b['events'][0]['step'] = 2
        b['events'][0]['snapshot']['after']['target'] = [1, 0, 0]
        self.assertFalse(divergence(a, b)['same_physical_prefix'])

    def test_no_numeric_change_and_unequal_lengths(self):
        a = self.episode(); b = copy.deepcopy(a)
        b['events'][0]['snapshot']['selected_roots'] = ['target']
        self.assertIsNone(divergence(a, b))
        self.assertEqual(first_difference([1], [1, 2]), 1)
        self.assertIsNone(first_difference([1], [1]))


if __name__ == '__main__': unittest.main()
