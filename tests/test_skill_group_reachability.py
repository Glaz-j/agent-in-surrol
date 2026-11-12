import ast
import contextlib
import io
import unittest
from types import SimpleNamespace

import numpy as np

from repro.skill_group_reachability.compiler import specialized_prelude
from repro.skill_group_reachability.flow import specialize_function, supported
from repro.skill_group_suites.suites import preserve_suites
from repro.skill_groups.compiler import extract_cells
from repro.skill_groups.runtime import prelude
from tests.test_skill_groups import Robot, version, rule


class ReachabilityTests(unittest.TestCase):
    def compare(self, source, *args, globals_=None):
        tree = ast.parse(source)
        tree.body[0] = specialize_function(tree.body[0], 'move_to')
        changed = ast.unparse(ast.fix_missing_locations(preserve_suites(tree)))
        outcomes = []
        for code in (source, changed):
            events = []
            scope = {'events': events, **(globals_ or {})}
            exec(code, scope)
            try:
                value = scope['fixture']('move_to', *args)
                error = None
            except Exception as exc:
                value, error = None, (type(exc), str(exc))
            outcomes.append((events, value, error))
        self.assertEqual(*outcomes)
        return outcomes[0], changed

    def test_direct_return_and_dead_local_binding(self):
        result, changed = self.compare('def fixture(method):\n    events.append("before")\n    return local\n    local = object().jaws_blocked', globals_={'local': 9})
        self.assertIs(result[2][0], UnboundLocalError)
        self.assertNotIn('jaws_blocked', changed)
        self.assertEqual(result[0], ['before'])

    def test_method_elimination_keeps_local_classification(self):
        result, _ = self.compare('def fixture(method):\n    if method == "set_gripper":\n        local = 1\n    return local', globals_={'local': 9})
        self.assertIs(result[2][0], UnboundLocalError)

    def test_closure_cell_remains_unbound(self):
        result, _ = self.compare('def fixture(method):\n    def read():\n        return captured\n    return read()\n    captured = 7', globals_={'captured': 9})
        self.assertIs(result[2][0], NameError)

    def test_nested_helper_branch_binding_is_retained(self):
        result, _ = self.compare('def fixture(method):\n    def helper():\n        if method == "set_gripper":\n            local = 1\n        return local\n    return helper()', globals_={'local': 9})
        self.assertIs(result[2][0], UnboundLocalError)

    def test_shadowed_method_parameter_is_not_specialized(self):
        result, _ = self.compare('def fixture(method):\n    def helper(method):\n        if method == "set_gripper":\n            return 7\n        return 2\n    return helper("set_gripper")')
        self.assertEqual(result[1], 7)

    def test_comprehension_target_does_not_become_outer_local(self):
        result, _ = self.compare('def fixture(method):\n    return item\n    items = [item for item in (1, 2)]', globals_={'item': 9})
        self.assertEqual(result[1], 9)

    def test_both_return_branches_preserve_condition_effects(self):
        source = 'def fixture(method, flag):\n    if events.append("condition") or flag:\n        return 1\n    else:\n        return 2\n    events.append(object().jaws_blocked)'
        for flag in (True, False):
            result, changed = self.compare(source, flag)
            self.assertEqual(result[0], ['condition'])
            self.assertNotIn('jaws_blocked', changed)

    def test_conditional_return_keeps_reachable_error(self):
        source = 'def fixture(method, flag):\n    if flag:\n        return 1\n    return object().jaws_blocked'
        result, changed = self.compare(source, False)
        self.assertIs(result[2][0], AttributeError)
        self.assertIn('jaws_blocked', changed)

    def test_break_continue_and_zero_iteration_else(self):
        source = 'def fixture(method, items):\n    for item in items:\n        if item == 1:\n            continue\n        else:\n            break\n        events.append(object().jaws_blocked)\n    else:\n        events.append("else")\n    return len(events)'
        for values in ([], [1], [1, 2]):
            self.compare(source, values)

    def test_raise_retains_prior_effects(self):
        result, changed = self.compare('def fixture(method):\n    events.append("before")\n    raise RuntimeError("native")\n    events.append(object().jaws_blocked)')
        self.assertEqual(result[2], (RuntimeError, 'native'))
        self.assertNotIn('jaws_blocked', changed)

    def test_unsupported_scope_construct_is_rejected_before_pruning(self):
        for source in ('return None\nx = (i for i in [])', 'return None\nglobal x',
                       'return None\nmatch x:\n    case y:\n        pass'):
            with self.assertRaises(ValueError):
                supported(source)


class DispatchTests(unittest.TestCase):
    def compare(self, source, v, *, policy=None, robot_class=Robot, fail_at=None):
        cells, graph = extract_cells([{'title': 'fixture', 'code': source}], rule(8), 'psm')
        outcomes = []
        emitted = None
        for emitter in (prelude, specialized_prelude):
            robot = robot_class([], fail_at=fail_at)
            scope = {'robo': robot, 'np': np}
            emitted = emitter(graph, [v], policy or {'kind': 'fixed', 'version': v['id']})
            code = emitted + '\n' + cells[0]['code']
            error = None
            with contextlib.redirect_stdout(io.StringIO()) as logs:
                try:
                    exec(code, scope)
                except Exception as exc:
                    error = (type(exc), str(exc))
            values = {name: vars(scope[name]) for name in ('a', 'b', 'c') if name in scope}
            outcomes.append((robot.events, robot.queries, values, scope['hs_context_0']['memory'], error, logs.getvalue()))
        self.assertEqual(*outcomes)
        return outcomes[0], emitted

    def test_polymorphic_early_return_preserves_native_failure_and_memory(self):
        class MixedRobot(Robot):
            def set_gripper(self, close=True, *, arm=0, steps=4):
                self.events.append(('grip', close, arm, steps))
                return SimpleNamespace(jaws_blocked=bool(close))
        v = version()
        v['applicability'] = 'group.get("has_grip", False) and (method == "move_to" or method == "set_gripper")'
        v['body'] = 'result = original(args)\nif method == "move_to":\n    memory["reached"] = result.reached\n    return result\nmemory["blocked"] = result.jaws_blocked\nreturn result'
        for fail_at in (None, 2):
            self.compare('a = robo.move_to([1,0,0], -1)\nb = robo.set_gripper(True)\nc = robo.move_to([2,0,0], -1)',
                         v, robot_class=MixedRobot, fail_at=fail_at)

    def test_impossible_guard_evaluation_and_exception_are_retained(self):
        v = version()
        v['applicability'] = 'args["absent"] and method == "set_gripper"'
        v['body'] = 'result = original(args)\nmemory["blocked"] = result.jaws_blocked\nreturn result'
        result, emitted = self.compare('a = robo.move_to([1,0,0], -1)', v)
        self.assertEqual(result[4], (KeyError, "'absent'"))
        self.assertNotIn('def hs_version_0_move_to', emitted)
        self.assertIn('def hs_guard_0_move_to', emitted)
        result, _ = self.compare('a = robo.move_to([1,0,0], -1)', v, policy={'kind': 'none'})
        self.assertIsNone(result[4])
        self.assertEqual(len(result[0]), 1)

    def test_dual_arm_guard_keeps_native_pair_return_and_dispatch(self):
        class PairRobot(Robot):
            n_arms = 2
            def set_gripper(self, close=True, *, arm=0, steps=4):
                self.events.append(('grip', close, arm, steps))
                return SimpleNamespace(jaws_blocked=bool(close))
            def move_to_both(self, xyz0, gripper0, xyz1, gripper1, **kwargs):
                self.events.append(('pair', xyz0, gripper0, xyz1, gripper1, kwargs))
                return SimpleNamespace(first=SimpleNamespace(reached=True), second=SimpleNamespace(reached=True))
        v = version()
        v['applicability'] = 'group.get("has_grip", False) and (method == "move_to" or method == "set_gripper")'
        v['body'] = 'result = original(args)\nif method == "move_to":\n    memory["reached"] = result.reached\n    return result\nmemory["blocked"] = result.jaws_blocked\nreturn result'
        result, emitted = self.compare('a = robo.set_gripper(True)\nb = robo.move_to_both([1,0,0], -1, [2,0,0], -1)\nc = robo.move_to([3,0,0], -1)', v, robot_class=PairRobot)
        self.assertIsNone(result[4])
        self.assertEqual(len(result[0]), 3)
        self.assertNotIn('def hs_version_0_move_to_both', emitted)
        self.assertIn('def hs_guard_0_move_to_both', emitted)

    def test_impossible_guard_false_falls_back_with_identical_logs(self):
        v = version()
        v['applicability'] = 'group.get("has_grip", False) and method == "set_gripper"'
        v['body'] = 'result = original(args)\nmemory["blocked"] = result.jaws_blocked\nreturn result'
        result, emitted = self.compare('a = robo.move_to([1,0,0], -1)', v)
        self.assertIsNone(result[4])
        self.assertEqual(len(result[0]), 1)
        self.assertNotIn('jaws_blocked', emitted)


if __name__ == '__main__':
    unittest.main()
