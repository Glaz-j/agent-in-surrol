from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
import unittest

from repro.recovery_interruptible_motion.control import SegmentedMotion
from repro.recovery_interruptible_motion.analysis import collapse


@dataclass(frozen=True)
class Move:
    start_xyz: tuple
    final_xyz: tuple
    steps_used: int
    max_steps: int
    reached: bool = False
    terminated: bool = False
    truncated: bool = False


class Robot:
    def __init__(self, target_steps=99, horizon=99):
        self.clock = 0; self.target_steps = target_steps; self.horizon = horizon
        self.calls = []; self.queries = 0

    def move_to(self, xyz, gripper, **kwargs):
        self.calls.append(kwargs)
        before = self.clock
        self.clock += max(0, min(kwargs['max_steps'], self.target_steps-self.clock, self.horizon-self.clock))
        return Move((before, 0, 0), (self.clock, 0, 0), self.clock-before,
            kwargs['max_steps'], reached=self.clock == self.target_steps,
            truncated=self.clock == self.horizon)

    def state(self):
        self.queries += 1
        raise AssertionError('transparency mode must not add state queries')


class SegmentationTests(unittest.TestCase):
    def check(self, robot, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            SegmentedMotion(robot, Path(d)/'records')
            result = robot.move_to([9, 0, 0], -1, **kwargs)
            event = json.loads((Path(d)/'records/events.jsonl').read_text())
        self.assertEqual(robot.queries, 0)
        self.assertEqual(result.steps_used, sum(c['steps_used'] for c in event['chunks']))
        return result, event

    def test_aggregate_covers_all_chunks_and_original_start(self):
        robot = Robot(); r, e = self.check(robot, max_steps=5)
        self.assertEqual([c['max_steps'] for c in robot.calls], [2, 2, 1])
        self.assertEqual((r.start_xyz, r.steps_used, r.max_steps), ((0, 0, 0), 5, 5))

    def test_reached_stops_without_extra_physical_call(self):
        robot = Robot(target_steps=3); r, e = self.check(robot, max_steps=8)
        self.assertEqual(len(robot.calls), 2)
        self.assertTrue(r.reached); self.assertEqual(r.steps_used, 3)

    def test_horizon_does_not_restart_motion(self):
        robot = Robot(horizon=3); r, e = self.check(robot, max_steps=8)
        self.assertEqual(len(robot.calls), 2)
        self.assertTrue(r.truncated); self.assertEqual(r.max_steps, 8)

    def test_orientation_history_is_preserved_by_delegation(self):
        for key in ('target_yaw', 'target_pitch'):
            robot = Robot(); r, e = self.check(robot, max_steps=8, **{key: 0.0})
            self.assertEqual(len(robot.calls), 1)
            self.assertFalse(e['segmented'])
            self.assertEqual(robot.calls[0][key], 0.0)

    def test_zero_budget_retains_native_zero_call(self):
        robot = Robot(); r, e = self.check(robot, max_steps=0)
        self.assertEqual(len(robot.calls), 1)
        self.assertEqual(r.steps_used, 0)
        self.assertFalse(e['segmented'])

    def test_coalescing_checks_native_commands_and_aggregate(self):
        robot = Robot(); result, event = self.check(robot, max_steps=5)
        trace = []
        for chunk in event['chunks']:
            trace.append({'name': 'move_to', 'arguments': {'arm': 0, 'xyz': [9, 0, 0],
                'gripper': -1.0, 'target_angle': None, 'tol': None, 'step_clip': None,
                'max_steps': chunk['max_steps']}, 'before': [{'step': chunk['start_xyz'][0]}],
                'after': [{'step': chunk['final_xyz'][0]}], 'returned': {'log': {'result': dict(chunk)}}})
        folded = collapse(trace, [event])
        self.assertEqual(len(folded), 1)
        self.assertEqual(folded[0]['before'], [{'step': 0}])
        self.assertEqual(folded[0]['returned']['log']['result'], event['returned'])
        trace[1]['arguments']['gripper'] = 1.0
        with self.assertRaises(ValueError):
            collapse(trace, [event])


if __name__ == '__main__':
    unittest.main()
