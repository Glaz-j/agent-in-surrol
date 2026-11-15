import ast
import copy
from types import SimpleNamespace
import unittest

from repro.recovery_context.representation import (
    continuations, describe, expressions, features, schema)


class ContextRepresentationTests(unittest.TestCase):
    def test_following_cells_are_inspected_without_executing_source(self):
        cells = [{'code': 'raise RuntimeError("never execute runtime")'},
                 {'code': 'print(pl_move(g, gripper=1))\nev_snapshot(0)'},
                 {'code': 's = pl_observe()\nprint(pl_grip(True, arm=1))\nev_snapshot(1)'},
                 {'code': 'pl_move(target, gripper=-1)\nev_snapshot(2)'}]
        before = copy.deepcopy(cells)
        contexts = continuations(cells)
        self.assertEqual(contexts[0], {'operation': 'close', 'arm': 1, 'jaw': -1, 'observes_before': True})
        self.assertEqual(contexts[1]['operation'], 'move')
        self.assertEqual(contexts[2]['operation'], 'end')
        self.assertEqual(cells, before)
        cells[1]['code'] = 'ev_snapshot(1)'
        with self.assertRaisesRegex(ValueError, 'mapping'):
            continuations(cells)

    def test_unknown_control_flow_and_argument_effects_are_not_guessed(self):
        snippets = ['if ok:\n    pl_grip(True)', 'helper()\npl_grip(True)',
                    'pl_move(helper(), gripper=1)', 'ok and pl_grip(True)',
                    'pl_move(g.tolist(), gripper=1)', 'for x in xs:\n    pl_move(x, 1)']
        for snippet in snippets:
            self.assertEqual(describe(ast.parse(snippet).body)['operation'], 'unknown', snippet)
        self.assertEqual(describe(ast.parse('print(pl_grip(False))').body)['operation'], 'release')
        self.assertEqual(describe(ast.parse('pl_grip(close=flag)').body)['operation'], 'grip_unknown')

    def test_geometry_and_static_features_match_compiled_public_expressions(self):
        previous = SimpleNamespace(grasp_point=[.1, .2, .3], place_point=[.4, .5, .6],
                                   holding=False, steps_left=42)
        result = SimpleNamespace(reached=False, steps_used=4, final_dist=.03, final_xyz=[.1, .1, .2])
        state = SimpleNamespace(world_scale=2., n_arms=2)
        target = [.11, .18, .4]
        point = {'features': [0., .5, 1.5, 0., 0., .04, .8, 1., 0.], 'arm': 0,
                 'cached_state': vars(previous) | {'world_scale': state.world_scale},
                 'last_move': {'target_xyz': target, 'final_xyz': result.final_xyz}}
        context = {'operation': 'close', 'arm': 1, 'jaw': -1, 'observes_before': False}
        env = dict(previous=previous, result=result, state=state, target=target,
                   cap=8, gripper=1, budget=40, arm=0)
        for mode in ('state', 'geometry', 'continuation'):
            actual = features(point, mode, context)
            compiled = [eval(s, {'__builtins__': {'min': min, 'max': max, 'float': float}}, env)
                        for s in expressions(mode, context)]
            self.assertEqual(actual, compiled)
            self.assertEqual(len(actual), len(schema(mode)[0]))
        # Relative geometry is invariant to a common translation and scale.
        moved = copy.deepcopy(point)
        for key in ('grasp_point', 'place_point'):
            moved['cached_state'][key] = [2*v+3 for v in moved['cached_state'][key]]
        for key in ('target_xyz', 'final_xyz'):
            moved['last_move'][key] = [2*v+3 for v in moved['last_move'][key]]
        moved['cached_state']['world_scale'] *= 2
        for a, b in zip(features(point, 'geometry'), features(moved, 'geometry')):
            self.assertAlmostEqual(a, b)
        moved['last_move']['final_xyz'][0] = float('nan')
        with self.assertRaisesRegex(ValueError, 'finite'):
            features(moved, 'geometry')


if __name__ == '__main__':
    unittest.main()
