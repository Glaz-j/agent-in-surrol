import ast
import json
import unittest

from repro.recovery_rebinding.compiler import plan, recipe_allowed, jaw_expression, application
from repro.program_learning.analysis import python_cells
from repro.program_learning.artifacts import ROOT, read


def responses(code):
    return [{'tool_calls': [{'function': {'name': 'python', 'arguments': json.dumps({'code': code})}}]}]


class BindingRefreshTests(unittest.TestCase):
    def test_refresh_follows_derived_values_and_keeps_numeric_mutation(self):
        p = plan(responses('s=robo.state(); g=np.array(s.grasp_point); high=g[2]+.1\n'
                           'h=np.array([g[0],g[1],high]); h[2]=3.7\nrobo.move_to(h,1)'))
        self.assertEqual(p['motions'][0]['recipes'], [0, 1, 2, 3, 4])
        self.assertEqual(p['motions'][0]['refreshed_bindings'], ['g', 'h', 'high', 's'])

    def test_an_unassigned_observation_does_not_refresh_a_cached_binding(self):
        p = plan(responses('s=robo.state(); g=np.array(s.grasp_point); print(robo.state()); robo.move_to(g,1)'))
        self.assertEqual(p['motions'][0]['recipes'], [0, 1])

    def test_unknown_recipe_and_conditional_motion_are_rejected(self):
        for code in ('s=robo.state(); g=custom(s.grasp_point); robo.move_to(g,1)',
                     's=robo.state(); g=np.array(s.grasp_point)\nif s.holding:\n    robo.move_to(g,1)'):
            with self.assertRaises(ValueError): plan(responses(code))

    def test_guard_does_not_double_evaluate_dynamic_source_expressions(self):
        self.assertTrue(jaw_expression(ast.parse('robo.move_to([0,0,0], 1)', mode='eval').body).value)
        self.assertFalse(jaw_expression(ast.parse('robo.move_to([0,0,0], gripper=-1)', mode='eval').body).value)
        with self.assertRaises(ValueError): jaw_expression(ast.parse('robo.move_to(p, choose())', mode='eval').body)
        self.assertFalse(recipe_allowed(ast.parse('s=robo.state(step=3)').body[0]))

    def test_alpha_renaming_preserves_recipe_structure(self):
        a = plan(responses('s=robo.state(); g=np.array(s.grasp_point); robo.move_to(g,1)'))
        b = plan(responses('view=robo.state(); target=np.array(view.grasp_point); robo.move_to(target,1)'))
        self.assertEqual(a['motions'][0]['recipes'], b['motions'][0]['recipes'])

    def test_all_exposed_parents_compile_for_every_control(self):
        source = ROOT/'runs/recovery-policy-learning-v1-20261116'
        if not (source/'objects.json').exists(): self.skipTest('exposed parent fixtures unavailable')
        pair = read(source/'objects.json')['base']['pair']
        ref = {'path': 'docs/recovery-program-context-feasibility-v1.md', 'sha256': 'a'*64}
        for pid in range(3):
            parent = read(source/'parents'/f'{pid}.json')
            for mode, endpoint in (('none', False), ('none', True), ('all', False), ('open_jaw', False), ('open_jaw', True)):
                app = application(parent, pair, ref, mode=mode, endpoint=endpoint)
                self.assertEqual(app['program']['max_episode_steps'], parent['max_episode_steps'])
                self.assertEqual(app['policy_edits'], [])
                self.assertEqual(app['binding_refresh']['source_action_edits'], [])
                original_moves = sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name) and n.func.value.id == 'robo'
                    and n.func.attr in ('move_to', 'move_to_both')
                    for c in python_cells(parent['responses']) for n in ast.walk(ast.parse(c['code'])))
                compiled_moves = sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                    and n.func.id in ('pl_move', 'pl_both')
                    for c in app['program']['candidate']['cells'][1:] for n in ast.walk(ast.parse(c['code'])))
                self.assertEqual(compiled_moves, original_moves)


if __name__ == '__main__':
    unittest.main()
