import ast
import contextlib
import io
import unittest
from types import SimpleNamespace

import numpy as np

from repro.skill_group_flow.compiler import Specialize
from repro.skill_group_flow.constants import fold_constants
from repro.skill_group_suites.suites import preserve_suites
from repro.skill_group_suites.compiler import specialized_prelude
from repro.skill_groups.runtime import prelude
from repro.skill_groups.compiler import extract_cells
from tests.test_skill_groups import Robot, version, rule


def compiled(source, method='set_gripper'):
    tree = ast.parse(source)
    tree.body = fold_constants(Specialize(method).block(tree.body))
    return ast.unparse(ast.fix_missing_locations(preserve_suites(tree)))


class RequiredSuiteTests(unittest.TestCase):
    def compare(self, source, **extra):
        outcomes = []
        for text in (source, compiled(source)):
            events = []
            def observe(value):
                events.append(('observe', value))
                return value
            env = dict(method='set_gripper', events=events, observe=observe, **extra)
            error = None
            try:
                exec(text, env)
            except Exception as exc:
                error = (type(exc), str(exc))
            outcomes.append((events, error, env.get('answer')))
        self.assertEqual(*outcomes)
        return outcomes[0]

    def test_empty_if_retains_observation_and_else(self):
        source = "if observe(flag):\n    if method == 'move_to':\n        events.append('unreachable')\nelse:\n    events.append('else')\nanswer = 7"
        for flag in (True, False):
            self.compare(source, flag=flag)

    def test_constant_folding_can_empty_an_unknown_suite(self):
        source = "phase = ''\nif observe(True):\n    if phase == 'move':\n        events.append('unreachable')\nanswer = 7"
        self.assertEqual(self.compare(source)[0], [('observe', True)])

    def test_required_for_body_keeps_iterator_effects_and_else(self):
        source = "for item in observe([1, 2]):\n    if method == 'move_to':\n        events.append('unreachable')\nelse:\n    events.append('loop_else')\nanswer = item"
        self.compare(source)

    def test_while_condition_and_termination_are_preserved(self):
        source = "values = [True, True, False]\nwhile observe(values.pop(0)):\n    if method == 'move_to':\n        events.append('unreachable')\nanswer = len(values)"
        self.compare(source)

    def test_condition_exception_is_not_erased(self):
        source = "if observe(1 / 0):\n    if method == 'move_to':\n        events.append('unreachable')"
        self.assertIs(self.compare(source)[1][0], ZeroDivisionError)

    def test_empty_function_body_preserves_implicit_none(self):
        source = "def helper():\n    if method == 'move_to':\n        return 1\nanswer = helper()"
        self.compare(source)

    def test_full_dispatch_preserves_queries_memory_returns_and_exceptions(self):
        class MixedRobot(Robot):
            def set_gripper(self, close=True, *, arm=0, steps=4):
                self.events.append(('grip', close, arm, steps))
                return SimpleNamespace(jaws_blocked=bool(close))
        v = version()
        v['applicability'] = 'True'
        v['body'] = "s = robo.state()\nif not s.holding:\n    if method == 'move_to':\n        memory['moves'] = memory.get('moves', 0) + 1\nresult = original(args)\nif method == 'set_gripper':\n    memory['blocked'] = result.jaws_blocked\nreturn result"
        cells, graph = extract_cells([{'title': 'fixture', 'code':
            'a = robo.move_to([1,0,0], -1)\nb = robo.set_gripper(True)\nc = robo.move_to([2,0,0], -1)'}], rule(8), 'psm')
        for fail_at in (None, 2):
            outcomes = []
            for emit in (prelude, specialized_prelude):
                robot = MixedRobot([], fail_at=fail_at)
                scope = {'robo': robot, 'np': np}
                error = None
                code = emit(graph, [v], {'kind': 'fixed', 'version': v['id']})+'\n'+cells[0]['code']
                with contextlib.redirect_stdout(io.StringIO()) as logs:
                    try:
                        exec(code, scope)
                    except RuntimeError as exc:
                        error = str(exc)
                outcomes.append((robot.events, robot.queries, vars(scope['a']), vars(scope['b']),
                    scope['hs_context_0']['memory'], 'c' in scope, error, logs.getvalue()))
            self.assertEqual(*outcomes)
            self.assertEqual(outcomes[0][4], {'moves': 2, 'blocked': True})


if __name__ == '__main__':
    unittest.main()
