import unittest

from scripts.review_native_failures import public_events


class FailureReviewTests(unittest.TestCase):
    def trace(self):
        return [{'name': 'move_to', 'arguments': {'arm': 1}, 'returned': {
                    'step': 12, 'state': {'success': False},
                    'log': {'result': {'reached': False, 'angle_reached': True}}}},
                {'name': 'set_gripper', 'arguments': {'arm': 1, 'close': True},
                 'returned': {'step': 15, 'log': {'result': {'steps_used': 3, 'grasp_constraint': False}}}}]

    def test_only_public_unmet_motion_precedes_closure(self):
        trace = self.trace()
        self.assertEqual(len(public_events(trace)), 1)
        trace[0]['returned']['log']['result']['reached'] = True
        trace[0]['after'] = [{'success': False, 'reached': False}]
        self.assertEqual(public_events(trace), [])

    def test_terminal_goal_and_other_arm_do_not_trigger(self):
        for change in ('terminal', 'other_arm'):
            trace = self.trace()
            if change == 'terminal':
                trace[0]['returned']['state']['success'] = True
            else:
                trace[1]['arguments']['arm'] = 0
            self.assertEqual(public_events(trace), [])

    def test_missing_feedback_is_unknown(self):
        trace = self.trace()
        del trace[0]['returned']['log']
        self.assertEqual(public_events(trace), [])


if __name__ == '__main__':
    unittest.main()
