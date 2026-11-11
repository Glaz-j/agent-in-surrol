import ast
import copy
import unittest

from scripts.efficiency_parameters import SpeedMultiplier


class ParameterBoundaryTests(unittest.TestCase):
    def test_changes_only_movement_speed_and_preserves_other_arguments(self):
        code = "robo.move_to([1,2,3], gripper=-1, max_steps=7, step_clip=0.03)\nrobo.set_gripper(True, steps=4)"
        before = ast.parse(code)
        transform = SpeedMultiplier(1.3)
        after = transform.visit(copy.deepcopy(before))
        self.assertEqual(transform.changed_calls, 1)
        self.assertEqual(ast.dump(after.body[1]), ast.dump(before.body[1]))
        first_before, first_after = before.body[0].value, after.body[0].value
        self.assertEqual(ast.dump(first_before.args[0]), ast.dump(first_after.args[0]))
        for left, right in zip(first_before.keywords, first_after.keywords):
            if left.arg != "step_clip":
                self.assertEqual(ast.dump(left), ast.dump(right))

    def test_default_and_cap(self):
        class Robot:
            world_scale = 5
            def move_to(self, target, **kw):
                self.kw = kw
        for code, expected in (("robo.move_to([1,2,3])", .026),
                               ("robo.move_to([1,2,3], step_clip=.05)", .05)):
            robot = Robot()
            tree = ast.fix_missing_locations(SpeedMultiplier(1.3).visit(ast.parse(code)))
            exec(compile(tree, "<test>", "exec"), {"robo": robot})
            self.assertAlmostEqual(robot.kw["step_clip"], expected)


if __name__ == "__main__":
    unittest.main()
