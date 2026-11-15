import ast
import unittest

from repro.program_learning.artifacts import ROOT, read, original_program
from repro.recovery_native_sources.registry import registered
from repro.recovery_binding_interventions.compiler import application, operations_for
from repro.recovery_binding_learning.compiler import application as baseline_application, NONE
from scripts.run_fresh_source_replay import MAPPING


class InterventionCompiler(unittest.TestCase):
    def test_target_scope_and_invalid_indices(self):
        block = {'statement': 11, 'context': {'private_roots': ['s', 'u', 'g', 'goal']}}
        self.assertEqual(operations_for(block, 11, 2, 'refresh_z'), ['keep', 'keep', 'refresh_z', 'keep'])
        self.assertEqual(operations_for(block, 9, 2, 'refresh'), ['keep'] * 4)
        for index in (-1, 4, True):
            with self.subTest(index=index), self.assertRaises(ValueError): operations_for(block, 11, index, 'refresh')

    def test_only_dispatch_and_experimental_arguments_change(self):
        base = read(ROOT/'runs/recovery-binding-policy-preflight-v2-20261116/base.json')
        ref = {'path': 'tests/test_binding_interventions.py', 'sha256': '0'*64}
        with registered(MAPPING):
            parent = original_program(100, 'NeedlePick')
            original = baseline_application(parent, base, ref, NONE)
            app = application(parent, base, ref, statement=11, binding_index=2, operation='refresh_z')
        self.assertEqual(app['binding_intervention']['no_edit_program_sha256'], original['program']['sha256'])
        seen = []
        for i, (before, after) in enumerate(zip(original['program']['candidate']['cells'], app['program']['candidate']['cells'])):
            tree = ast.parse(after['code'])
            if i == 0:
                fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'pl_online_decide')
                self.assertEqual(fn.args.args.pop().arg, 'experimental_operations')
                assignment = next(n for n in fn.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                                  and n.targets[0].id == 'operations')
                self.assertEqual(ast.unparse(assignment.value), 'experimental_operations')
                assignment.value = ast.parse("pl_binding_policy(payload['bindings'], payload['context'])", mode='eval').body
            else:
                for node in tree.body:
                    if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'pl_online_decide':
                        seen.append(ast.literal_eval(node.value.args.pop()))
            self.assertEqual(ast.dump(tree, include_attributes=False), ast.dump(ast.parse(before['code']), include_attributes=False))
        self.assertEqual(seen, [b['operations'] for b in app['binding_intervention']['planned_operations']])
        self.assertEqual(sum(op != 'keep' for row in seen for op in row), 1)
        self.assertEqual(len(original['program']['candidate']['cells']), len(app['program']['candidate']['cells']))
        self.assertEqual(original['program']['candidate']['finish'], app['program']['candidate']['finish'])


if __name__ == '__main__': unittest.main()
