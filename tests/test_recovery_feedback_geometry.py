import copy
import unittest
from scripts.audit_recovery_feedback_geometry import translation_under_stationary_goal, interval, normalized


def state(step=0):
    return {'world_scale': 5., 'grasp_point': [1., 2., 3.], 'tip_pos': [1., 2., 4.],
            'object_pos': [1., 2., 2.9], 'desired_goal': [2., 3., 4.], 'place_point': [2., 3., 4.],
            'tip_euler': [0., 0., 0.], 'object_yaw': 0., 'arm': 0, 'n_arms': 1,
            'step': step, 'steps_left': 50-step, 'holding': False, 'jaw_opening': 1.,
            'terminated': False, 'truncated': False}


class FeedbackGeometryTests(unittest.TestCase):
    def test_stationary_goal_recovers_independently_moving_grasp_tip_and_object(self):
        a, b = state(), state(3)
        b['grasp_point'] = [1.1, 2.2, 2.7]
        b['tip_pos'] = [1.2, 2.3, 3.5]
        b['object_pos'] = [1.3, 2.4, 2.8]
        r = interval(a, b, normalized(a), normalized(b))
        self.assertTrue(r['stationary_goal'])
        self.assertLess(max(r['reconstruction_max_error_m'].values()), 1e-12)

    def test_moving_goal_is_an_explicit_counterexample_to_unconditional_recovery(self):
        a, b = state(), state(1)
        for field in ('grasp_point', 'tip_pos', 'object_pos', 'desired_goal', 'place_point'):
            b[field] = [x+.5 for x in b[field]]
        r = interval(a, b, normalized(a), normalized(b))
        self.assertFalse(r['stationary_goal'])
        self.assertGreater(r['reconstruction_max_error_m']['grasp_point'], .09)
        self.assertLess(r['identity_max_error_m'], 1e-12)

    def test_incomplete_malformed_or_changed_wire_states_are_rejected(self):
        a, b = state(), state(1)
        before, after = normalized(a), normalized(b)
        for bad in ([1, 2], [1, True, 3], [1, float('nan'), 3]):
            changed = copy.deepcopy(before); changed['desired_goal_minus_grasp_m'] = bad
            with self.assertRaises(ValueError): translation_under_stationary_goal(changed, after)
        changed = copy.deepcopy(before); changed['holding'] = True
        with self.assertRaises(ValueError): interval(a, b, changed, after)


if __name__ == '__main__': unittest.main()
