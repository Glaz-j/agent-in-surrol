"""Native public dataclass replay, with no simulator episode."""
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest

from repro.code_as_action.surrol_adapter import State, Move
from repro.recovery_motion_progress.control import ProgressMotion
from repro.recovery_motion_progress.analysis import replay


class TraceStub:
    world_scale = 5.0
    def __init__(self):
        self.clock = 0; self.trace = []
    def observation(self):
        return State(step=self.clock, steps_left=50-self.clock, tip_pos=(0., 0., 0.),
            tip_euler=(0., 0., 0.), jaw_opening=0., object_pos=(0., 0., 0.), object_yaw=0.,
            grasp_point=(0., 0., 0.), achieved_goal=(0., 0., 0.), desired_goal=(1., 0., 0.),
            goal_dist=1., holding=True, success=False, terminated=False, truncated=False, world_scale=5.)
    def state(self, arm=0, step=-1):
        state = self.observation(); data = asdict(state)
        self.trace.append({'name': 'view_env_state', 'arguments': {'arm': arm, 'step': step},
            'before': [data], 'after': [data], 'returned': {'state': data}})
        return state
    def move_to(self, xyz, gripper, **kwargs):
        before = asdict(self.observation()); self.clock += kwargs['max_steps']
        result = Move(target_xyz=tuple(xyz), start_xyz=(0., 0., 0.), final_xyz=(0., 0., 0.),
            final_dist=1., reached=False, steps_used=kwargs['max_steps'], max_steps=kwargs['max_steps'],
            terminated=False, truncated=False)
        args = {k: v for k, v in kwargs.items() if k not in ('target_yaw', 'target_pitch')}
        args.update(xyz=list(xyz), gripper=float(gripper), target_angle=None)
        self.trace.append({'name': 'move_to', 'arguments': args, 'before': [before],
            'after': [asdict(self.observation())], 'returned': {'log': {'result': asdict(result)}}})
        return result
    def set_gripper(self, **kwargs):
        raise AssertionError('not used')
    def move_to_both(self, **kwargs):
        raise AssertionError('not used')


class ProgressReplayTests(unittest.TestCase):
    def evidence(self):
        robot = TraceStub()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'journal'; ProgressMotion(robot, dest)
            robot.state()
            robot.move_to([1., 0., 0.], -1, max_steps=8)
            robot.state()
            robot.move_to([1., 0., 0.], -1, max_steps=6)
            recorded = [json.loads(s) for s in (dest/'events.jsonl').read_text().splitlines()]
        return json.loads(json.dumps(robot.trace)), recorded

    def test_all_calls_and_zero_step_decisions_replay(self):
        trace, recorded = self.evidence(); result = replay(trace, recorded)
        self.assertEqual(result['holding_stagnation_stops'], 1)
        self.assertEqual(result['zero_step_repeated_target_returns'], 1)
        self.assertEqual(result['paid_probes'], 1)
        self.assertEqual(result['first_stop_step'], 2)

    def test_invented_holding_evidence_is_rejected(self):
        trace, recorded = self.evidence()
        trace[2]['returned']['state']['holding'] = False
        with self.assertRaises(ValueError):
            replay(trace, recorded)

    def test_omitted_probe_is_rejected(self):
        trace, recorded = self.evidence()
        del trace[2]
        with self.assertRaises(ValueError):
            replay(trace, recorded)


if __name__ == '__main__':
    unittest.main()
