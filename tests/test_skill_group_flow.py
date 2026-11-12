import ast
import contextlib
import io
import unittest

from repro.skill_group_flow.constants import fold_constants
from repro.skill_group_flow.compiler import specialized_prelude
from repro.skill_groups.compiler import extract_cells
from tests.test_skill_group_specialization import SpecializationTests
from tests.test_skill_groups import rule, version


def transform(source):
    tree = ast.parse(source)
    tree.body = fold_constants(tree.body)
    return ast.unparse(ast.fix_missing_locations(tree))


class ConstantFlowTests(unittest.TestCase):
    def compare(self, source, names, **inputs):
        outcomes = []
        for code in (source, transform(source)):
            state = dict(inputs)
            with contextlib.redirect_stdout(io.StringIO()) as stream: exec(code, state)
            outcomes.append(([state[name] for name in names], stream.getvalue()))
        self.assertEqual(*outcomes)

    def test_dead_phase_return_field_is_removed_without_touching_callback(self):
        source = "phase = ''\nresult = original()\nif phase == 'approach':\n    answer = result.reached\nelse:\n    answer = 'unchanged'"
        changed = transform(source)
        self.assertNotIn('reached', changed)
        self.compare(source, ['answer'], original=lambda: None)

    def test_unknown_physical_branch_cannot_be_assumed_successful(self):
        source = "phase = ''\nif sensed:\n    phase = 'approach'\nanswer = phase == 'approach'"
        for sensed in (True, False): self.compare(source, ['answer'], sensed=sensed)
        self.assertIn('phase ==', transform(source))

    def test_loop_updates_invalidate_literals_before_and_after_loop(self):
        source = "value = 0\nseen = []\nfor step in range(count):\n    seen.append(value)\n    value = value + 1\nanswer = value"
        for count in (0, 1, 4): self.compare(source, ['seen', 'answer'], count=count)

    def test_helper_closure_reads_latest_binding(self):
        source = "value = 0\ndef helper():\n    return value\nvalue = 3\nanswer = helper()"
        self.compare(source, ['answer'])

    def test_comprehension_shadowing_is_preserved(self):
        source = "value = 9\nanswer = [value for value in [1, 2, 3]]\nafter = value"
        self.compare(source, ['answer', 'after'])

    def test_different_literal_types_do_not_merge(self):
        source = "if sensed:\n    value = False\nelse:\n    value = 0\nanswer = type(value).__name__"
        for sensed in (True, False): self.compare(source, ['answer'], sensed=sensed)

    def test_flag_after_method_branch_specializes_gripper_return(self):
        cells, graph = extract_cells([{'title': 'fixture', 'code': 'r = robo.set_gripper(True)'}], rule(4), 'psm')
        v = version()
        v['applicability'] = 'True'
        v['body'] = "phase = ''\nif method == 'move_to':\n    phase = 'move'\nresult = original(args)\nif phase == 'move':\n    memory['arrived'] = result.reached\nreturn result"
        source = specialized_prelude(graph, [v], {'kind': 'fixed', 'version': v['id']})
        self.assertNotIn('result.reached', source)
        self.assertIn('hs_native_set_gripper', source)


if __name__ == '__main__': unittest.main()
