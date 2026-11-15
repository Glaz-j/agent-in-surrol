import copy
import unittest
import numpy as np

from repro.recovery_grasp_synthesis.proposal import validate_population
from repro.recovery_grasp_synthesis.feedback import normalized, payload
from repro.recovery_grasp_synthesis.packing import pack, unpack


def population():
    return {'programs': [{'id': 'first', 'rationale': 'test', 'monitor_expression': 'budget > 0',
        'repair_body': 'return result', 'failure_boundary': 'test'},
        {'id': 'second', 'rationale': 'test', 'monitor_expression': 'not state.holding',
         'repair_body': 'if budget < 1:\n    return result\nreturn result', 'failure_boundary': 'test'}]}


class GraspSynthesis(unittest.TestCase):
    def test_identity_and_absolute_clock_monitor_rejected(self):
        validate_population(population())
        for expression in ('state.seed == 4100', 'state.success', 'state.step > 22'):
            value = population(); value['programs'][0]['monitor_expression'] = expression
            with self.assertRaises(ValueError): validate_population(value)
        value = population(); value['programs'][0]['repair_body'] = 'robo._backend.close()\nreturn result'
        with self.assertRaises(ValueError): validate_population(value)

    def test_distinct_bodies_and_exact_fields_required(self):
        value = population(); value['programs'][1]['repair_body'] = 'return result'
        with self.assertRaises(ValueError): validate_population(value)
        value = population(); value['programs'][0]['extra'] = 'hidden'
        with self.assertRaises(ValueError): validate_population(value)

    def test_no_outcome_branch_drops_all_execution_feedback(self):
        trajectory = {'success': False, 'motions': [], 'monitor_events': []}
        cases = [{'program': 0, 'condition': 'fault', **{k: trajectory for k in
            ('xy_endpoint_control', 'regrasp_no_binding_update', 'regrasp_with_xy')}}]
        data = {'source_programs': {'0': ['x = 1']}, 'baseline': {'body': 'return result'}, 'cases': cases}
        a, b = payload(data, True), payload(data, False)
        self.assertEqual(unpack(a.pop('execution_feedback')), data['cases'])
        self.assertEqual(b.pop('execution_feedback'), [])
        self.assertEqual(a, b)

    def test_packing_preserves_dual_arm_and_failed_trajectories(self):
        state = {'holding': False, 'steps_left': 3, 'relative_point': [1.23456789, -2.2, .03]}
        motion = {'name': 'move_to_both', 'simultaneous_arms': [{'arm': i, 'before': state, 'after': state} for i in (0, 1)], 'physical_steps': 1}
        trajectory = {'success': False, 'motions': [motion], 'monitor_events': [{'repaired': True}]}
        cases = [{'program': 0, 'condition': c, **{k: trajectory for k in
            ('xy_endpoint_control', 'regrasp_no_binding_update', 'regrasp_with_xy')}} for c in ('clean', 'fault')]
        packed = pack(cases)
        self.assertEqual(unpack(packed), cases)
        self.assertEqual(len(packed['states']), 1)
        self.assertEqual(len(packed['trajectories']), 1)

    def test_relative_geometry_is_translation_invariant(self):
        state = {'world_scale': 5., 'grasp_point': [1., 2., 3.], 'arm': 0, 'n_arms': 1,
            'steps_left': 20, 'holding': False, 'jaw_opening': .3, 'terminated': False, 'truncated': False,
            'tip_pos': [1.1, 2.2, 3.3], 'object_pos': [1.2, 2.1, 3.1],
            'desired_goal': [1.3, 2.4, 3.5], 'place_point': [1.3, 2.4, 3.5],
            'tip_euler': [0., 0., .4], 'object_yaw': .3}
        shifted = copy.deepcopy(state)
        for k in ('grasp_point', 'tip_pos', 'object_pos', 'desired_goal', 'place_point'):
            shifted[k] = (np.asarray(shifted[k])+[4., -3., 7.]).tolist()
        a, b = normalized(state), normalized(shifted)
        for key in a:
            np.testing.assert_allclose(a[key], b[key], atol=1e-12)


if __name__ == '__main__': unittest.main()
