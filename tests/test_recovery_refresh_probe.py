import ast
import contextlib
import io
import json
from types import SimpleNamespace
import unittest

import numpy as np

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_rebinding.compiler import application as reference
from repro.recovery_refresh_learning.compiler import application, function_bodies


class FixedRefreshProbeTests(unittest.TestCase):
    def test_generated_local_name_cannot_read_experimental_checkpoint(self):
        base = {'pair': {'repair_body': 'return result', 'monitor_expression': 'not result.reached'}}
        _, repair = function_bodies(base, 'simple', 'simple', 0, 'saved = index\nindex = 0\nreturn result')
        tree = ast.parse('def probe(result):\n    pass')
        tree.body[0].body = repair
        scope = {'pl_counter': [1], 'json': json}
        exec(compile(ast.fix_missing_locations(tree), '<probe>', 'exec'), scope)
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(UnboundLocalError):
            scope['probe'](object())

    def test_selected_skip_does_not_disable_later_simple_recovery(self):
        base = {'pair': {'repair_body': 'return result', 'monitor_expression': 'not result.reached'}}
        monitor, repair = function_bodies(base, 'simple', 'simple', 1, None)
        signature = 'def probe(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):\n    pass'
        tree = ast.parse(signature)
        tree.body[0].body = monitor
        scope = {'pl_counter': [0], 'pl_repair_count': [0], 'np': np, 'json': json}
        exec(compile(ast.fix_missing_locations(tree), '<probe>', 'exec'), scope)
        state = SimpleNamespace(holding=False, n_arms=2, world_scale=5., tip_pos=[0,0,0], grasp_point=[.1,0,0], step=12)
        previous = SimpleNamespace(holding=True, steps_left=40)
        result = SimpleNamespace(reached=False, steps_used=3, final_dist=.02)
        for index, expected in ((0, True), (1, False), (2, True)):
            scope['pl_counter'][0] = index+1
            with contextlib.redirect_stdout(io.StringIO()) as output:
                decision = scope['probe'](state, previous, result, [1,0,0], -1, 0, None, None, None, None, 5, 30)
            self.assertEqual(decision, expected)
            event = json.loads(output.getvalue().split(' ', 1)[1])
            self.assertEqual(event['checkpoint'], index)
            self.assertFalse(event['features']['fresh_holding'])
            self.assertTrue(event['features']['cached_holding'])
            self.assertEqual(scope['pl_repair_count'], [0])

    def test_generated_body_cannot_access_source_globals_or_evaluator(self):
        root = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
        parent, base = read(root/'parents/0.json'), read(root/'base.json')
        ref = {'path': 'docs/recovery-refresh-learning-interface-v1.md', 'sha256': 'a'*64}
        for code in ('g[0] = 1\nreturn result', 'print(state.success)\nreturn result'):
            with self.assertRaises(ValueError):
                application(parent, base, ref, checkpoint=0, body=code)

    def test_reference_skip_and_forced_body_preserve_source_and_transport(self):
        root = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
        base = read(root/'base.json')
        ref = {'path': 'docs/recovery-refresh-learning-interface-v1.md', 'sha256': 'a'*64}
        for pid in range(3):
            parent = read(root/'parents'/f'{pid}.json')
            original = reference(parent, base['pair'], ref, mode='open_jaw', endpoint=True)
            digests = set()
            for args in ({}, {'checkpoint': 0}, {'checkpoint': 0, 'body': 'return result'}):
                app = application(parent, base, ref, **args)
                self.assertEqual(app['program']['candidate']['cells'][1:], original['program']['candidate']['cells'][1:])
                self.assertEqual(app['program']['max_episode_steps'], parent['max_episode_steps'])
                digests.add(app['refresh_recovery_probe']['transport_sha256'])
            self.assertEqual(len(digests), 1)


if __name__ == '__main__':
    unittest.main()
