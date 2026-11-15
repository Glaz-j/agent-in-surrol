import ast
import unittest

from repro.recovery_rebinding_prefix.compiler import delay_recipes, application
from repro.program_learning.artifacts import ROOT, read


class SharedPrefixTests(unittest.TestCase):
    def test_refresh_waits_for_public_boundary_without_delaying_source(self):
        cells = [{'code': ''}, {'code': 'seen.append("refresh")\nseen.append("source")'}]
        result = delay_recipes(cells, [1], [{'statement': 0, 'recipes': [0]}], 'all', 6)
        code = compile(result[1]['code'], '<scheduled-refresh>', 'exec')
        for step, expected in ((0, ['source']), (5, ['source']), (6, ['refresh', 'source'])):
            scope = {'pl_clock': [step], 'seen': []}
            exec(code, scope)
            self.assertEqual(scope['seen'], expected)

    def test_open_jaw_guard_still_applies_after_boundary(self):
        cells = [{'code': ''}, {'code': 'if False:\n    seen.append("refresh")\nseen.append("source")'}]
        result = delay_recipes(cells, [1], [{'statement': 0, 'recipes': [0, 1]}], 'open_jaw', 6)
        scope = {'pl_clock': [9], 'seen': []}
        exec(compile(result[1]['code'], '<scheduled-refresh>', 'exec'), scope)
        self.assertEqual(scope['seen'], ['source'])

    def test_unaccounted_source_or_refresh_statements_are_rejected(self):
        with self.assertRaises(ValueError):
            delay_recipes([{'code': ''}, {'code': 'x=1\ny=2'}], [1], [], 'all', 6)
        with self.assertRaises(ValueError):
            delay_recipes([{'code': ''}, {'code': 'x=1'}], [1], [{'statement': 2, 'recipes': [0]}], 'all', 6)

    def test_all_nine_exposed_applications_compile(self):
        root = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
        ref = {'path': 'docs/recovery-rebinding-prefix-v1.md', 'sha256': 'a'*64}
        pair = read(root/'base.json')['pair']
        for pid in range(3):
            parent = read(root/'parents'/f'{pid}.json')
            for mode, endpoint in (('all', False), ('open_jaw', False), ('open_jaw', True)):
                app = application(parent, pair, ref, mode=mode, endpoint=endpoint)
                self.assertEqual(app['program']['max_episode_steps'], parent['max_episode_steps'])
                self.assertEqual(app['binding_refresh']['source_action_edits'], [])
                count = sum(isinstance(n, ast.If) and ast.unparse(n.test) == 'pl_clock[0] >= 6'
                    for c in app['program']['candidate']['cells'][1:] for n in ast.walk(ast.parse(c['code'])))
                self.assertEqual(count, len(app['binding_refresh']['inserted']))


if __name__ == '__main__':
    unittest.main()
