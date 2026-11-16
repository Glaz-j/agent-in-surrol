import copy
import unittest
from scripts.analyze_suffix_control_boundaries import shared_boundary


def episode(target):
    return {'trace': [{'name': 'view_env_state', 'arguments': {}, 'before': [{'step': 0}],
                       'returned': {'object_pos': [0, 0, 0]}},
                      {'name': 'move_to', 'arguments': {'target': target},
                       'before': [{'step': 0, 'steps_left': 50, 'holding': False}], 'returned': {}}],
            'actions': [], 'initial_scene_sha256': 'scene', 'initial_observation_sha256': 'observation'}


class SharedBoundaryTests(unittest.TestCase):
    def test_different_calls_at_an_exact_common_observable_boundary(self):
        result = shared_boundary([episode(0), episode(1), episode(0), episode(1)])
        self.assertTrue(result['matched_observable_boundary'])
        self.assertEqual(result['shared_public_prefix_length'], 1)
        self.assertEqual(result['shared_prefix_queries'], 1)

    def test_same_clock_does_not_hide_different_physical_state(self):
        a, b = episode(0), episode(1)
        b['trace'][1]['before'][0]['holding'] = True
        result = shared_boundary([a, b])
        self.assertFalse(result['matched_observable_boundary'])
        self.assertFalse(result['checks']['same_public_boundary_states'])

    def test_equal_current_state_does_not_hide_different_actions(self):
        a, b = episode(0), episode(1)
        for e in (a, b):
            e['trace'][1]['before'][0].update(step=1, steps_left=49)
        a['actions'] = [{'step': 0, 'requested': [0], 'applied': [0]}]
        b['actions'] = [{'step': 0, 'requested': [1], 'applied': [0]}]
        self.assertFalse(shared_boundary([a, b])['matched_observable_boundary'])
        b['actions'] = copy.deepcopy(a['actions'])
        self.assertTrue(shared_boundary([a, b])['matched_observable_boundary'])
        b['actions'] = []
        with self.assertRaises(ValueError): shared_boundary([a, b])

    def test_identical_or_exhausted_trace_has_no_divergence_boundary(self):
        a, b = episode(0), episode(0)
        self.assertEqual(shared_boundary([a, b])['status'], 'identical_complete_public_traces')
        b['trace'].pop()
        result = shared_boundary([a, b])
        self.assertEqual(result['status'], 'one_or_more_traces_exhausted')
        self.assertFalse(result['matched_observable_boundary'])

    def test_different_initial_scene_invalidates_later_matching_boundary(self):
        a, b = episode(0), episode(1)
        b['initial_scene_sha256'] = 'different-scene'
        self.assertFalse(shared_boundary([a, b])['matched_observable_boundary'])


if __name__ == '__main__': unittest.main()
