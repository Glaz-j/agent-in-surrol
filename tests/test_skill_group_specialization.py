import ast
import contextlib
import io
import unittest
from types import SimpleNamespace

import numpy as np
from repro.skill_groups.compiler import extract_cells
from repro.skill_groups.runtime import prelude
from repro.skill_group_specialization.compiler import Specialize, specialized_prelude
from tests.test_skill_groups import Robot, version, rule


class SpecializationTests(unittest.TestCase):
    def test_move_and_grip_returns_preserve_memory_and_public_effects(self):
        class MixedRobot(Robot):
            def set_gripper(self, close=True, *, arm=0, steps=4):
                self.events.append(('grip', close, arm, steps))
                return SimpleNamespace(jaws_blocked=bool(close))
        v = version()
        v['applicability'] = "method in ('move_to', 'set_gripper')"
        v['body'] = "result = original(args)\nif method == 'move_to':\n    memory['reached'] = result.reached\nelse:\n    memory['blocked'] = result.jaws_blocked\nreturn result"
        source = 'a = robo.move_to([1,0,0], -1)\nb = robo.set_gripper(True)\nc = robo.move_to([2,0,0], -1)'
        cells, graph = extract_cells([{'title': 'fixture', 'code': source}], rule(8), 'psm')
        outcomes = []
        for emit in (prelude, specialized_prelude):
            robot = MixedRobot([])
            scope = {'robo': robot, 'np': np}
            code = emit(graph, [v], {'kind': 'fixed', 'version': v['id']})+'\n'+cells[0]['code']
            with contextlib.redirect_stdout(io.StringIO()) as logs: exec(code, scope)
            outcomes.append((robot.events, robot.queries, vars(scope['a']), vars(scope['b']),
                             scope['hs_context_0']['memory'], logs.getvalue()))
        self.assertEqual(*outcomes)
        self.assertEqual(outcomes[0][4], {'reached': True, 'blocked': True})

    def test_method_inapplicable_body_is_not_dispatched(self):
        cells, graph = extract_cells([{'title': 'fixture', 'code': 'r = robo.move_to([1,0,0], -1)'}], rule(8), 'psm')
        v = version()
        v['applicability'] = "method == 'set_gripper' and args['close']"
        v['body'] = "result = original(args)\nmemory['blocked'] = result.jaws_blocked\nreturn result"
        source = specialized_prelude(graph, [v], {'kind': 'fixed', 'version': v['id']})
        self.assertNotIn('jaws_blocked', source)
        robot = Robot([])
        with contextlib.redirect_stdout(io.StringIO()): exec(source+'\n'+cells[0]['code'], {'robo': robot, 'np': np})
        self.assertEqual(len(robot.events), 1)

    def test_partial_evaluation_preserves_short_circuit_values_and_effects(self):
        expressions = ["method == 'move_to' and tick()", "method != 'move_to' and tick()",
                       "tick() and method == 'move_to'", "tick() or method == 'move_to'",
                       "method == 'move_to' or tick()", "method not in ('move_to',) or tick()"]
        for expression in expressions:
            for value in ([], [3], 0, 7):
                tree = Specialize('move_to').visit(ast.parse(expression, mode='eval'))
                outcomes = []
                for code in (expression, ast.unparse(ast.fix_missing_locations(tree))):
                    effects = []
                    def tick(): effects.append('called'); return value
                    outcomes.append((eval(code, {'method': 'move_to', 'tick': tick}), effects))
                self.assertEqual(*outcomes)

    def test_nested_helper_parameter_keeps_its_lexical_scope(self):
        source = "def helper(method):\n    return method == 'set_gripper'\nanswer = helper('set_gripper')\nouter = method == 'move_to'"
        tree = ast.parse(source)
        tree.body = Specialize('move_to').block(tree.body)
        scope = {}
        exec(compile(ast.fix_missing_locations(tree), '<fixture>', 'exec'), scope)
        self.assertTrue(scope['answer'])
        self.assertTrue(scope['outer'])


if __name__ == '__main__': unittest.main()
