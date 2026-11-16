import copy
import unittest
from scripts.analyze_contact_refresh_effects import endpoint_changes


def fixture():
    before = {'step': 4, 'steps_left': 46, 'world_scale': 5., 'holding': False,
              'grasp_point': [1.02, 2., 3.], 'tip_pos': [1., 2., 3.5]}
    after = {**before, 'step': 6, 'steps_left': 44, 'tip_pos': [1.02, 2., 3.]}
    args = {'arm': 0, 'xyz': [1., 2., 3.], 'gripper': 1., 'target_angle': None, 'tol': None, 'step_clip': .02}
    source = {'name': 'move_to', 'arguments': args, 'after': [before]}
    recovery = {'name': 'move_to', 'arguments': {**args, 'xyz': before['grasp_point']},
                'before': [before], 'after': [after], 'returned': {'log': {'result': {'reached': True}}}}
    return [source, {'name': 'view_env_state'}, recovery], [{'step': 4, 'repair_steps': 2}], [{'physical_call_indices': [2]}]


class ContactEffectsTests(unittest.TestCase):
    def test_describes_changed_target_separately_from_attachment(self):
        trace, events, witnesses = fixture()
        r = endpoint_changes(trace, events, witnesses, regrasp_enabled=False)[0]
        self.assertTrue(r['target_changed']); self.assertTrue(r['reached_commanded_target'])
        self.assertFalse(r['holding_after']); self.assertAlmostEqual(r['target_change_mm'], 4.)
        self.assertEqual(r['remaining_steps_after'], 44)

    def test_rejects_unrelated_motion_or_changed_action_parameter(self):
        trace, events, witnesses = fixture()
        for mutate in ('clock', 'target', 'speed'):
            changed = copy.deepcopy(trace)
            if mutate == 'clock': changed[0]['after'][0]['step'] = 3
            elif mutate == 'target': changed[2]['arguments']['xyz'] = [9., 9., 9.]
            else: changed[2]['arguments']['step_clip'] = .05
            with self.assertRaises(ValueError): endpoint_changes(changed, events, witnesses, regrasp_enabled=False)

if __name__ == '__main__': unittest.main()
