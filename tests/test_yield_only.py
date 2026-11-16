from pathlib import Path
import tempfile
import unittest

from tests.test_motion_progress import StalledRobot
from repro.recovery_yield_only.control import YieldOnlyMotion


class YieldOnlyTests(unittest.TestCase):
    def test_repeated_target_consumes_native_steps_and_fresh_queries(self):
        robot = StalledRobot()
        with tempfile.TemporaryDirectory() as tmp:
            YieldOnlyMotion(robot, Path(tmp)/'events')
            first = robot.move_to([1, 0, 0], -1, max_steps=8)
            second = robot.move_to([1, 0, 0], -1, max_steps=6)
        self.assertEqual((first.steps_used, second.steps_used, robot.steps, robot.queries), (2, 2, 4, 2))

    def test_no_holding_preserves_full_budget(self):
        robot = StalledRobot(False)
        with tempfile.TemporaryDirectory() as tmp:
            YieldOnlyMotion(robot, Path(tmp)/'events')
            robot.move_to([1, 0, 0], -1, max_steps=8)
        self.assertEqual((robot.steps, robot.queries), (8, 3))


if __name__ == '__main__':
    unittest.main()
