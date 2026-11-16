from dataclasses import dataclass
from pathlib import Path
import tempfile
import unittest
import json

from tests.test_interruptible_motion import Move
from repro.recovery_motion_progress.control import ProgressMotion


@dataclass(frozen=True)
class Observation:
    holding: bool
    terminated: bool = False
    truncated: bool = False


class StalledRobot:
    world_scale = 5.0
    def __init__(self, holding=True):
        self.holding = holding; self.steps = 0; self.queries = 0; self.calls = []
    def state(self, arm=0, step=-1):
        self.queries += 1
        return Observation(self.holding)
    def move_to(self, xyz, gripper, **kwargs):
        n = kwargs['max_steps']; self.steps += n; self.calls.append(kwargs)
        return Move((0, 0, 0), (0, 0, 0), n, n)
    def set_gripper(self, close=True, *, arm=0, steps=4):
        self.steps += steps
        return Observation(self.holding)
    def move_to_both(self, **kwargs):
        self.steps += kwargs['max_steps']
        return Observation(self.holding)


class ProgressTests(unittest.TestCase):
    def test_holding_stop_and_repeat_have_complete_costs(self):
        r = StalledRobot()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'events'; ProgressMotion(r, dest)
            first = r.move_to([1, 0, 0], -1, max_steps=8)
            r.state()
            second = r.move_to([1, 0, 0], -1, max_steps=6)
            self.assertEqual((first.steps_used, second.steps_used, r.steps, r.queries), (2, 0, 2, 2))
            logs = [json.loads(s) for s in (dest/'events.jsonl').read_text().splitlines()]
            moves = [e for e in logs if e['kind'] == 'move']
            self.assertEqual([m['reason'] for m in moves], ['holding_stagnation', 'repeat_stagnation'])
            self.assertEqual(moves[1]['native_start'], moves[1]['native_stop'])

    def test_nonholding_keeps_native_budget_and_charges_queries(self):
        r = StalledRobot(False)
        with tempfile.TemporaryDirectory() as tmp:
            ProgressMotion(r, Path(tmp)/'events')
            result = r.move_to([1, 0, 0], -1, max_steps=8)
        self.assertEqual(result.steps_used, 8)
        self.assertEqual(r.queries, 3)

    def test_open_jaw_and_explicit_rotation_are_not_stagnation_stops(self):
        for kwargs in ({'gripper': 1}, {'gripper': -1, 'target_yaw': 0.0}, {'gripper': -1, 'target_pitch': 0.0}):
            r = StalledRobot()
            with tempfile.TemporaryDirectory() as tmp:
                ProgressMotion(r, Path(tmp)/'events')
                result = r.move_to([1, 0, 0], max_steps=8, **kwargs)
            self.assertEqual((result.steps_used, r.queries), (8, 0))

    def test_other_physical_commands_invalidate_repeat_suppression(self):
        for intervention in ('grip', 'different_target', 'both'):
            r = StalledRobot()
            with tempfile.TemporaryDirectory() as tmp:
                ProgressMotion(r, Path(tmp)/'events')
                r.move_to([1, 0, 0], -1, max_steps=8)
                if intervention == 'grip': r.set_gripper(True, steps=1)
                elif intervention == 'different_target': r.move_to([2, 0, 0], -1, max_steps=8)
                else: r.move_to_both([0, 0, 0], -1, [0, 0, 0], -1, max_steps=1)
                result = r.move_to([1, 0, 0], -1, max_steps=8)
                self.assertEqual(result.steps_used, 2)


if __name__ == '__main__':
    unittest.main()
