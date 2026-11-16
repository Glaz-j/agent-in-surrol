import unittest
from scripts.analyze_recovery_continuation_costs import physical_calls, clean_reference


class ContinuationCostTests(unittest.TestCase):
    def test_two_arms_share_one_clock(self):
        trace = [{'name': 'move_to_both', 'arguments': {},
            'before': [{'step': 2}, {'step': 2}], 'after': [{'step': 5}, {'step': 5}]}]
        self.assertEqual(physical_calls(trace, [])[0]['physical_steps'], 3)

    def test_different_arm_cannot_establish_suffix_match(self):
        source = [{'trace_index': 0, 'primitive': 'move_to', 'arm': 0}]
        clean = [{'trace_index': 0, 'primitive': 'move_to', 'arm': 1}]
        self.assertFalse(clean_reference({'physical_call_indices': [1]}, source, clean, 30)['aligned'])

    def test_reference_includes_clean_repair_before_continuation(self):
        source = [{'trace_index': 0, 'primitive': 'move_to', 'arm': 0}]
        clean = [dict(source[0], start_step=0, end_step=8),
            {'primitive': 'set_gripper', 'arm': 0, 'start_step': 12}]
        reference = clean_reference({'physical_call_indices': [1]}, source, clean, 16)
        self.assertEqual(reference['observed_clean_suffix_steps'], 4)
        self.assertEqual(reference['clean_continuation_start_step'], 12)

    def test_repeated_witness_cannot_double_count_recovery(self):
        with self.assertRaises(ValueError):
            physical_calls([], [{'physical_call_indices': [1]}, {'physical_call_indices': [1]}])


if __name__ == '__main__':
    unittest.main()
