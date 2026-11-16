import ast
import unittest

from repro.recovery_suffix_scope import validate, application
from repro.program_learning.artifacts import ROOT, read, sha
from repro.recovery_native_sources.registry import registered
from scripts.run_fresh_source_replay import MAPPING


class ScopeTests(unittest.TestCase):
    def test_local_bindings_and_nested_scopes(self):
        for expression in (
            'len([op for op in continuation[1] if op[0] == 0]) > 1',
            'len([y for x in continuation[1] for y in x if y is not None]) > 1',
            'len([[y for y in x] for x in continuation[1]]) > 1',
            'len([a for a, b in [(1, 2)] if b > 0]) > 0',
        ):
            validate('return result', expression)

    def test_bound_names_do_not_leak_or_exist_before_binding(self):
        for expression in (
            'len([op for op in continuation[1]]) + op[0]',
            'len([op for op in op])',
            'len([x for x in continuation[1] if y for y in x])',
            'len([[y for y in x] for x in continuation[1] if y])',
        ):
            with self.assertRaises(ValueError): validate('return result', expression)

    def test_existing_restrictions_remain(self):
        for expression in (
            'len([continuation for continuation in [(True, ())]])',
            'len([op() for op in continuation[1]])',
            'len([op._private for op in continuation[1]])',
            'len([op.step for op in continuation[1]])',
            'state.success', 'robo.state()', '(x := 1)',
            'len(list(op for op in continuation[1]))',
        ):
            with self.assertRaises(ValueError): validate('return result', expression)
        with self.assertRaises(ValueError): validate('continuation = ()\nreturn result', 'True')

    def test_native_compile_preserves_original_expression(self):
        parent = read(ROOT/'runs/recovery-fresh-source-replay-v1-20261116/parents/5.json')
        refpath = ROOT/'docs/recovery-runtime-suffix-preflight-v1.md'
        expression = 'len([op for op in continuation[1] if op[0] == 0]) > 1'
        with registered(MAPPING):
            app = application(parent, {'path':refpath.relative_to(ROOT).as_posix(), 'sha256':sha(refpath)},
                body='return result', monitor=expression)
        header = ast.parse(app['program']['candidate']['cells'][0]['code'])
        monitor = next(n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == 'pl_monitor')
        self.assertEqual(ast.dump(monitor.body[0].value), ast.dump(ast.parse('bool('+expression+')', mode='eval').body))
        self.assertTrue(app['runtime_suffix']['source_preservation_after_removing_context']['only_native_api_wrapping'])


if __name__ == '__main__': unittest.main()
