import ast
import json
import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_native_sources.registry import registered
from repro.recovery_suffix_pairs.constructor import inventory, construct, source
from scripts.run_fresh_source_replay import MAPPING


def parent(code):
    return {'responses': [{'tool_calls': [{'function': {'name': 'python', 'arguments': json.dumps({'code': code})}}]}]}


class SuffixPairTests(unittest.TestCase):
    def test_saved_expression_input_write_rejects_rewrite(self):
        for extra in ('g[2] = 1', 'g = [1, 2, 3]', 'u = 2', 'helper(g)', 'alias = g'):
            p = parent('g = [0, 0, 0]\nu = 1\nh = g[2] + u\n'+extra+'\nrobo.move_to([g[0], g[1], h], -1)')
            with self.subTest(extra=extra):
                self.assertEqual(inventory(p)['candidates'][0]['status'], 'ineligible')

    def test_alias_formed_before_height_cannot_hide_later_mutation(self):
        for alias in ('g', 'np.asarray(g)', 'np.array(g, copy=False)', 'g[:]'):
            p = parent('g = [0, 0, 0]\nq = '+alias+'\nu = 1\nh = g[2] + u\nq[2] = 1\nrobo.move_to([g[0], g[1], h], -1)')
            with self.subTest(alias=alias):
                row = inventory(p)['candidates'][0]
                self.assertEqual(row['obstruction']['reason'], 'protected_value_written')

    def test_normal_numeric_expression_is_equal_but_binding_intervention_changes_continuation(self):
        # Semantic unit example only: no simulator success claim.
        code = 'g = [0.1, 0.2, 0.3]\nu = 0.05\nh = g[2] + 3.5*u\n'
        scope = {}; exec(code, scope)
        expr = inventory(parent(code+'robo.move_to([g[0], g[1], h], -1)'))['candidates'][0]['expression']
        self.assertEqual(scope['h'], eval(expr, scope))
        scope['g'] = [0.1, 0.2, 0.4]
        self.assertNotEqual(scope['h'], eval(expr, scope))

    def test_every_real_eligible_pair_compiles_and_restores_source(self):
        root = ROOT/'runs/recovery-fresh-source-replay-v1-20261116'
        if not (root/'manifest.json').exists():
            self.skipTest('published native source fixture unavailable')
        count = 0
        with registered(MAPPING):
            for case in read(root/'manifest.json')['cases']:
                original = read(root/'parents'/f"{case['program']}.json")
                before = json.dumps(original, sort_keys=True)
                for allocation in inventory(original)['candidates']:
                    if allocation['status'] != 'eligible':
                        continue
                    app = construct(original, allocation, {'path': 'tests/test_recovery_suffix_pairs.py', 'sha256': 'a'*64})
                    self.assertEqual(before, json.dumps(original, sort_keys=True))
                    self.assertTrue(app['source_restoration_verified'])
                    self.assertEqual(app['program']['max_episode_steps'], original['max_episode_steps'])
                    a, b = source(original)[2], source(app['program'])[2]
                    self.assertEqual([ast.dump(n) for _, _, n in a[:allocation['boundary']]],
                                     [ast.dump(n) for _, _, n in b[:allocation['boundary']]])
                    count += 1
        self.assertEqual(count, 4)


if __name__ == '__main__':
    unittest.main()
