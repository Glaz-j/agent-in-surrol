import ast
import unittest

from repro.program_learning.artifacts import ROOT, read, digest
from repro.recovery_joint.compiler import application as base_application
from repro.recovery_sequence.compiler import application


class SequenceCompilerTests(unittest.TestCase):
    def test_schedule_specialization_preserves_source_and_native_budget(self):
        root = ROOT/'runs/recovery-refined-body-prefix-v1-20261115'
        if not (root/'objects.json').exists():
            self.skipTest('frozen prefix source fixture unavailable')
        objects, parent = read(root/'objects.json'), read(root/'parents/0.json')
        ref = {'path': 'tests/test_recovery_sequence_compiler.py', 'sha256': 'a'*64}
        body = objects['base']['pair']['repair_body']
        scheduled = application(parent, objects['base'], ref, {1: body, 3: body}, candidate_id='sequence_test')
        baseline = base_application(parent, objects['base'], ref, body='return result', candidate_id='sequence_test', fixed_monitor='False')
        self.assertEqual(scheduled['program']['max_episode_steps'], baseline['program']['max_episode_steps'])
        self.assertEqual(scheduled['layout'], baseline['layout'])
        cells = scheduled['program']['candidate']['cells']
        original = baseline['program']['candidate']['cells']
        self.assertEqual(cells[0], original[0])
        for i, (cell, reference) in enumerate(zip(cells[1:], original[1:])):
            nodes = ast.parse(cell['code']).body
            self.assertEqual(ast.dump(ast.Module(body=nodes[:-3]+nodes[-1:], type_ignores=[]), include_attributes=False),
                             ast.dump(ast.parse(reference['code']), include_attributes=False))
            self.assertEqual(ast.literal_eval(nodes[-3].body[0].value), i in (1, 3))
            expected = body if i in (1, 3) else 'return result'
            self.assertEqual(ast.dump(ast.Module(body=nodes[-2].body, type_ignores=[]), include_attributes=False),
                             ast.dump(ast.parse(expected), include_attributes=False))
        self.assertNotIn('joint_recovery', scheduled)

    def test_invalid_schedule_is_rejected_before_compilation(self):
        for schedule in ({0: 'return result', 1: 'return result', 2: 'return result'}, {-1: 'return result'}, {'1': 'return result'}):
            with self.assertRaisesRegex(ValueError, 'at most two'):
                application({}, {}, {}, schedule, candidate_id='invalid')


if __name__ == '__main__':
    unittest.main()
