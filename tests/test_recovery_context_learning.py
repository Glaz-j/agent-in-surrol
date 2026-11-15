import ast
import copy
import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_joint import applicability, anchored
from repro.recovery_joint.compiler import application as original_application
from repro.recovery_context import learning, representation, compiler
from tests.test_recovery_joint import samples, HASH, BODY, monitor_env


def rows(mode):
    result = []
    for sample in samples():
        x = sample['features'][:8]
        if mode != 'state':
            x += [0.]*9
        if mode == 'continuation':
            x += [0., 0., 1., 0., 0., 0., 0., 1., 0., 0., 1., 0., 0., 0.]
        result.append({**sample, 'representation_mode': mode, 'context_features': x})
    return result


class ContextLearningTests(unittest.TestCase):
    def test_equal_geometry_can_have_distinct_learned_continuation_effects(self):
        fixture = []
        x = samples()[0]['features'][:8] + [0.]*9
        contexts = [
            {'operation': 'close', 'arm': 0, 'jaw': -1, 'observes_before': False},
            {'operation': 'release', 'arm': 0, 'jaw': 1, 'observes_before': False}]
        for cluster in range(3):
            for j, context in enumerate(contexts):
                # Constant continuation expressions only need the public arm.
                bits = [eval(e, {}, {'arm': 0}) for e in representation.expressions('continuation', context)[17:]]
                fixture.append({**samples()[0], 'id': f'{cluster}/{j}', 'cluster': str(cluster),
                                'representation_mode': 'continuation', 'context_features': x+bits,
                                'value': .5 if j == 0 else -.5})
        model = learning.fit(fixture, 'continuation', HASH)
        self.assertGreaterEqual(model['tree']['feature'], 17)
        for j, context in enumerate(contexts):
            self.assertEqual(learning.predict(model, fixture[j]['context_features'], baseline_active=True)['intervene'], j == 0)
            env = monitor_env(samples()[0]['features'])
            env['target'] = [0., 0., 0.]
            env['previous'].grasp_point = [0., 0., 0.]
            env['previous'].place_point = [0., 0., 0.]
            env['result'].final_xyz = [0., 0., 0.]
            self.assertEqual(eval(learning.monitor_expression(model, context, 'True'), {}, env), j == 0)

    def test_state_tree_and_decisions_match_existing_cluster_balanced_comparator(self):
        model = learning.fit(rows('state'), 'state', HASH)
        old = applicability.fit(samples(), HASH)
        self.assertEqual(model['tree'], old['tree'])
        self.assertEqual(model['fit'], old['fit'])
        entry = {'id': 'simple', 'body': BODY, 'model': old,
                 'support': anchored.build_support(old, samples())}
        for residual in (.1, 2., 9.):
            f = samples()[0]['features'][:]
            f[2] = residual
            for active in (False, True):
                expected = anchored.choose([entry], f, baseline_id='simple', baseline_active=active) is not None
                self.assertEqual(learning.predict(model, f[:8], baseline_active=active)['intervene'], expected)
                env = monitor_env(f)
                expr = learning.monitor_expression(model, None, repr(active))
                self.assertEqual(eval(expr, {}, env), expected)

    def test_same_capacity_geometry_and_context_compilation_match_predictions(self):
        context = {'operation': 'close', 'arm': 0, 'jaw': -1, 'observes_before': False}
        for mode in ('geometry', 'continuation'):
            model = learning.fit(rows(mode), mode, HASH)
            self.assertEqual(model['fit']['max_depth'], 3)
            for row in rows(mode):
                env = monitor_env(row['features'])
                env['target'] = [0., 0., 0.]
                env['previous'].grasp_point = [0., 0., 0.]
                env['previous'].place_point = [0., 0., 0.]
                env['result'].final_xyz = [0., 0., 0.]
                for active in (False, True):
                    expected = learning.predict(model, row['context_features'], baseline_active=active)['intervene']
                    self.assertEqual(eval(learning.monitor_expression(model, context, repr(active)), {}, env), expected)
            changed = copy.deepcopy(rows(mode))
            changed[0]['body_sha256'] = 'b'*64
            with self.assertRaisesRegex(ValueError, 'exact-body'):
                learning.fit(changed, mode, HASH)

    def test_native_compiler_preserves_actions_layout_and_body_for_every_mode(self):
        root = ROOT/'runs/recovery-joint-pilot-v1-20261115'
        if not (root/'objects.json').exists():
            self.skipTest('native parent fixture unavailable')
        base = read(root/'objects.json')['base']
        parent = read(root/'parents/0.json')
        ref = {'path': 'tests/test_recovery_context_learning.py', 'sha256': 'a'*64}
        original = original_application(parent, base, ref, body=BODY, candidate_id='context_test',
                                        fixed_monitor=base['pair']['monitor_expression'])
        for mode in representation.MODES:
            model = learning.fit(rows(mode), mode, HASH)
            app = compiler.application(parent, base, ref, body=BODY, model=model, candidate_id='context_test')
            self.assertEqual(app['layout'], original['layout'])
            self.assertEqual(app['policy_edits'], original['policy_edits'])
            cells = app['program']['candidate']['cells']
            prior_cells = original['program']['candidate']['cells']
            self.assertEqual(cells[0], prior_cells[0])
            for current, prior in zip(cells[1:], prior_cells[1:]):
                tree = ast.parse(current['code'])
                self.assertEqual(tree.body[-2].name, 'pl_monitor')
                tree.body.pop(-2)
                self.assertEqual(ast.dump(tree, include_attributes=False),
                                 ast.dump(ast.parse(prior['code']), include_attributes=False))


if __name__ == '__main__':
    unittest.main()
