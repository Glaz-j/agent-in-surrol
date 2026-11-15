import ast
import copy
import unittest
import numpy as np

from repro.program_learning.artifacts import ROOT, read, digest
from repro.recovery_online_binding.compiler import application, runtime, log_payload


class OnlineBindingTests(unittest.TestCase):
    def decide(self, mode, before, fresh, direct, roots, **kwargs):
        scope = {'np': np}
        exec(runtime(mode, 50), scope)
        inputs = dict(single=True, open_command=False, step=12, scale=5., used=0)
        inputs.update(kwargs)
        return scope['pl_online_decide'](before, fresh, direct, roots, **inputs)

    def test_current_discrepancy_budget_and_reference_preservation(self):
        before = {'g': [0., 0., 1.], 'high': 1.2}
        fresh = {'g': [.02, 0., 1.], 'high': 1.4}
        for mode, expected in [('none', []), ('partial', ['g']), ('full', ['g', 'high'])]:
            selected, triggered, distance = self.decide(mode, before, fresh, ['g'], ['g', 'high'])
            self.assertEqual(selected, expected)
            self.assertTrue(triggered)
            self.assertAlmostEqual(distance, .004)
        for change in ({'used': 1}, {'step': 50}, {'single': False}):
            selected, trigger, _ = self.decide('partial', before, fresh, ['g'], ['g', 'high'], **change)
            self.assertEqual(selected, [])
            self.assertFalse(trigger)
        self.assertFalse(self.decide('partial', before, before, ['g'], ['g', 'high'])[1])
        self.assertEqual(self.decide('open_jaw', before, before, ['g'], ['g', 'high'],
                                    open_command=True, used=3)[0], ['g', 'high'])

    def test_names_do_not_change_selection_and_nonfinite_values_fail(self):
        before = {'x': [0., 0., 0.], 'z': 2.}
        fresh = {'x': [0., .01, 0.], 'z': 3.}
        left = self.decide('partial', before, fresh, ['x'], ['x', 'z'])
        right = self.decide('partial', {'renamed': before['x'], 'reference': 2.},
                            {'renamed': fresh['x'], 'reference': 3.}, ['renamed'], ['reference', 'renamed'])
        self.assertEqual(left[1:], right[1:])
        self.assertEqual(right[0], ['renamed'])
        for scale in (0., float('nan')):
            with self.assertRaises(ValueError):
                self.decide('partial', before, fresh, ['x'], ['x', 'z'], scale=scale)
        fresh['x'][1] = float('inf')
        with self.assertRaises(ValueError):
            self.decide('partial', before, fresh, ['x'], ['x', 'z'])

    def test_real_sources_and_native_transport_are_unchanged(self):
        source = ROOT/'runs/recovery-joint-state-diagnostic-v2-20261116'
        base = read(source/'base.json')
        ref = {'path': 'docs/recovery-online-binding-v1.md', 'sha256': 'a'*64}
        for pid in range(3):
            parent = read(source/'parents'/f'{pid}.json')
            app = application(parent, base, ref, 'partial')
            plain = read(source/'prepared/plain'/f'{pid}.json')
            self.assertEqual(app['online_binding']['native_header_sha256'],
                             digest(plain['program']['candidate']['cells'][0]['code']))
            self.assertEqual(app['program']['max_episode_steps'], parent['max_episode_steps'])
            for new, old in zip(app['program']['candidate']['cells'][1:], plain['program']['candidate']['cells'][1:]):
                tree = ast.parse(new['code'])
                retained = []
                for node in tree.body:
                    rendered = ast.unparse(node)
                    if rendered.startswith(('pl_online_', "if '", 'if "', "print('ONLINE_BINDING_SITE '")):
                        # Only compiler-added conditional commits qualify.
                        if isinstance(node, ast.If) and 'in pl_online_selected' not in rendered:
                            retained.append(node)
                        continue
                    payload = log_payload(node, 'MEMORY_PATCH_EVENT')
                    if payload:
                        for i, key in enumerate(payload.keys):
                            if key.value == 'selected_roots':
                                payload.values[i] = ast.List(elts=[], ctx=ast.Load())
                    retained.append(node)
                tree.body = retained
                self.assertEqual(ast.dump(tree, include_attributes=False),
                                 ast.dump(ast.parse(old['code']), include_attributes=False))


if __name__ == '__main__':
    unittest.main()
