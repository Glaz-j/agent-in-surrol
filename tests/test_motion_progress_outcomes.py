import unittest

from scripts.analyze_motion_progress_outcomes import intervals, fault_exposure


def call(start, stop, name='move_to_both'):
    return {'name': name, 'arguments': {},
        'before': [{'step': start, 'holding': True} for _ in range(2)],
        'after': [{'step': stop, 'holding': True} for _ in range(2)]}


class OutcomeEvidenceTests(unittest.TestCase):
    def test_simultaneous_arms_count_once(self):
        rows = intervals([call(0, 2), call(2, 3)], 3)
        self.assertEqual(sum(r['stop']-r['start'] for r in rows), 3)

    def test_gap_and_inconsistent_arm_rejected(self):
        with self.assertRaises(ValueError):
            intervals([call(0, 2), call(3, 4)], 4)
        event = call(0, 2); event['after'][1]['step'] = 3
        with self.assertRaises(ValueError):
            intervals([event], 2)

    def test_fault_exposure_uses_applied_command_not_schedule_alone(self):
        actions = [{'step': i, 'requested': [0, 0, 0, 0, jaw], 'applied': [0, 0, 0, 0, 1]}
            for i, jaw in enumerate((1, -1))]
        events = [{'step': i, 'arm': 0, 'requested_jaw': jaw, 'applied_jaw': 1,
            'command_changed': jaw != 1, 'before': [{'holding': True}],
            'after': [{'holding': i == 0}]} for i, jaw in enumerate((1, -1))]
        status = {'scheduled': {'enabled': True, 'arm': 0, 'start_step': 0, 'stop_step_exclusive': 2},
            'observed_window_steps': 2, 'changed_command_steps': 1, 'holding_loss_steps': [1]}
        rows = intervals([call(0, 2)], 2)
        result = fault_exposure(actions, rows, events, status)
        self.assertEqual(result['changed_command_steps'], 1)
        self.assertEqual(result['holding_loss_steps'], [1])
        with self.assertRaises(ValueError):
            fault_exposure(actions, rows, events[1:], status)


if __name__ == '__main__':
    unittest.main()
