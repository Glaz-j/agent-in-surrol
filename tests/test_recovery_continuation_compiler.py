import ast
import unittest
from types import SimpleNamespace

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_joint.compiler import application as base_application
from repro.recovery_continuation.compiler import application


class ContinuationCompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = ROOT/'runs/recovery-refined-body-prefix-v1-20261115'
        if not (root/'objects.json').exists():
            raise unittest.SkipTest('frozen source fixture unavailable')
        cls.objects = read(root/'objects.json')
        cls.parent = read(root/'parents/0.json')
        cls.ref = {'path': 'tests/test_recovery_continuation_compiler.py', 'sha256': 'a'*64}

    def compile(self, **kw):
        return application(self.parent, self.objects['base'], self.ref, candidate_id='continuation_test', **kw)

    def test_source_header_and_physical_budget_are_preserved(self):
        base = self.objects['base']
        reference = base_application(self.parent, base, self.ref, candidate_id='continuation_test',
                                     body=base['pair']['repair_body'], fixed_monitor=base['pair']['monitor_expression'])
        for suffix in ('none', 'simple'):
            app = self.compile(checkpoint=1, body=base['pair']['repair_body'], suffix_policy=suffix)
            self.assertEqual(app['layout'], reference['layout'])
            self.assertEqual(app['program']['max_episode_steps'], reference['program']['max_episode_steps'])
            actual, original = (a['program']['candidate']['cells'] for a in (app, reference))
            self.assertEqual(actual[0], original[0])
            for a, b in zip(actual[1:], original[1:]):
                nodes = ast.parse(a['code']).body
                restored = ast.Module(body=nodes[:-3]+nodes[-1:], type_ignores=[])
                self.assertEqual(ast.dump(restored, include_attributes=False),
                                 ast.dump(ast.parse(b['code']), include_attributes=False))
            self.assertNotIn('joint_recovery', app)

    def test_skip_does_not_spend_recovery_slot_and_next_point_restores_policy(self):
        # Execute the actual compiled native ev_intervene, using mock public I/O.
        app = self.compile(checkpoint=1)
        cells = app['program']['candidate']['cells']
        runtime = next(n for n in ast.parse(cells[0]['code']).body
                       if isinstance(n, ast.FunctionDef) and n.name == 'ev_intervene')
        state = SimpleNamespace(step=0, steps_left=50, arm=0, terminated=False, truncated=False)
        result = SimpleNamespace(reached=False, terminated=False, truncated=False)
        scope = {'bool': bool, 'max': max, 'json': __import__('json'), 'print': lambda *a: None,
                 'pl_clock': [0], 'pl_repair_count': [0], 'ev_arm': [0],
                 'ev_last': [[result, [0, 0, 0], 1, 0, None, None, .01, .1, 5]],
                 'pl_cache': [state], 'ev_terminal': [False], 'pl_observe': lambda arm: state}
        exec(compile(ast.Module(body=[runtime], type_ignores=[]), '<native-intervene>', 'exec'), scope)
        # Use compiler-produced monitors; replace physical body only in this unit
        # fixture to isolate the native invocation ceiling and skip semantics.
        for index, expected_count in ((0, 1), (1, 1), (2, 2)):
            monitor = ast.parse(cells[index+1]['code']).body[-3]
            exec(compile(ast.Module(body=[monitor], type_ignores=[]), '<compiled-monitor>', 'exec'), scope)
            scope['pl_repair'] = lambda *a: result
            scope['ev_intervene']('check')
            self.assertEqual(scope['pl_repair_count'][0], expected_count)

    def test_only_requested_suffix_and_checkpoint_change(self):
        body = self.objects['base']['pair']['repair_body']
        left = self.compile(checkpoint=1, body=body, suffix_policy='none')
        right = self.compile(checkpoint=1, body=body, suffix_policy='simple')
        a, b = (app['program']['candidate']['cells'] for app in (left, right))
        self.assertEqual(a[:3], b[:3])  # header, point 0, intervention point 1
        self.assertNotEqual(a[3:], b[3:])
        self.assertEqual(left['continuation_probe']['source_statements_sha256'],
                         right['continuation_probe']['source_statements_sha256'])

    def test_invalid_or_ambiguous_allocation_is_rejected(self):
        for kwargs in ({'checkpoint': True}, {'checkpoint': -1}, {'checkpoint': 999},
                       {'body': 'return result'}, {'suffix_policy': 'unknown'},
                       {'prefix_policy': 'none', 'suffix_policy': 'simple'}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.compile(**kwargs)


if __name__ == '__main__':
    unittest.main()
