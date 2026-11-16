import unittest
from types import SimpleNamespace as State
import numpy as np

from repro.recovery_contact_refresh.bodies import proposal, ARMS
from repro.recovery_joint.compiler import validate_body


class ContactRefreshTests(unittest.TestCase):
    def run_body(self, name, *, open_jaw=True, contact=True, descending=True, budget=10):
        previous = State(arm=0, grasp_point=(1., 2., 3.))
        state = State(arm=0, grasp_point=(1.02, 2.01, 2.98), world_scale=5.,
                      holding=False, terminated=False, truncated=False)
        target = (1., 2., 3. if contact else 3.2)
        result = State(reached=False, terminated=False, truncated=False,
                       start_xyz=(1., 2., 4. if descending else 2.))
        calls = []
        def move(xyz, **kwargs):
            calls.append({'xyz': list(xyz), **kwargs}); return result
        ns = {'np': np}
        exec('def body(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget, robo):\n'+
             '\n'.join('    '+line for line in proposal(name)['body'].splitlines()), ns)
        returned = ns['body'](state, previous, result, target, 1 if open_jaw else -1,
                              0, None, None, .001, .02, 4, budget, State(move_to=move))
        self.assertIs(returned, result)
        return calls

    def test_refresh_uses_live_contact_without_extra_actions_or_budget(self):
        old = self.run_body('endpoint'); new = self.run_body('tracked_endpoint', budget=2)
        self.assertEqual(len(new), 1)
        self.assertEqual(old[0]['xyz'], [1., 2., 3.])
        self.assertEqual(new[0]['xyz'], [1.02, 2.01, 2.98])
        self.assertEqual(new[0]['max_steps'], 2)
        self.assertEqual({k:v for k,v in old[0].items() if k not in ('xyz','max_steps')},
                         {k:v for k,v in new[0].items() if k not in ('xyz','max_steps')})

    def test_transport_hover_and_ascending_motion_keep_original_target(self):
        for kwargs in ({'open_jaw': False}, {'contact': False}, {'descending': False}):
            self.assertEqual(self.run_body('endpoint', **kwargs), self.run_body('tracked_endpoint', **kwargs))

    def test_no_motion_with_no_budget_and_all_bodies_validate(self):
        self.assertEqual(self.run_body('tracked_endpoint', budget=0), [])
        for name in ARMS: validate_body(proposal(name)['body'])

if __name__ == '__main__': unittest.main()
