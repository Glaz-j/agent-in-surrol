import copy
import unittest
from repro.recovery_distribution_feedback.packing import pack, unpack
from repro.recovery_distribution_feedback.evidence import normalized


class DistributionFeedbackTests(unittest.TestCase):
    def example(self):
        state = {'holding': False, 'tip_euler': [0.1, -0.2, 0.3], 'steps_left': 9}
        trajectory = {'success': False, 'motions': [{'before': state, 'after': state}],
                      'observations': [{'state': state}]}
        return [{'program': 0, 'condition': 'fault', 'controllers': {
            'a': {'trajectory': trajectory}, 'b': {'trajectory': trajectory},
            'c': {'supported': False, 'disposition': 'compilation_rejected'},
            'd': {'valid': False, 'runtime_errors': [{'stage': 'tool_response'}], 'steps': 4}}}]

    def test_shared_states_round_trip_preserves_failures_without_mutation(self):
        cases = self.example(); before = copy.deepcopy(cases); packed = pack(cases)
        self.assertEqual(cases, before)
        self.assertEqual(unpack(packed), cases)
        self.assertEqual(len(packed['states']), 1)
        self.assertEqual(len(packed['trajectories']), 1)
        restored = unpack(packed)
        restored[0]['controllers']['a']['trajectory']['motions'][0]['before']['tip_euler'][0] = 9
        self.assertEqual(unpack(packed), cases)

    def test_simultaneous_arms_and_queries_survive_exactly(self):
        cases = self.example(); t = cases[0]['controllers']['a']['trajectory']
        t['motions'] = [{'simultaneous_arms': [{'before': {'x': 1}, 'after': {'x': 2}},
                                            {'before': {'x': 3}, 'after': {'x': 4}}]}]
        t['observations'] = [{'state': {'x': 5}}]
        self.assertEqual(unpack(pack(cases)), cases)

    def test_pose_retains_roll_pitch_and_excludes_evaluator_identity(self):
        s = {'world_scale': 5., 'grasp_point': [1., 2., 3.], 'tip_pos': [1.5, 2., 3.],
             'object_pos': [1., 2., 3.], 'desired_goal': [2., 2., 3.], 'place_point': [2., 2., 3.],
             'achieved_goal': [1., 2., 3.], 'tip_euler': [.1, -.2, .3], 'object_yaw': .4,
             'arm': 0, 'n_arms': 1, 'steps_left': 7, 'holding': False, 'jaw_opening': .5,
             'terminated': False, 'truncated': False, 'success': True, 'seed': 123, 'step': 43}
        value = normalized(s)
        self.assertEqual(value['tip_euler'], [.1, -.2, .3])
        self.assertEqual(value['tip_pos_minus_grasp_m'], [.1, 0., 0.])
        self.assertFalse({'success', 'seed', 'step', 'task'} & set(value))

if __name__ == '__main__': unittest.main()
