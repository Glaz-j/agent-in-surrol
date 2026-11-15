import ast
import copy
import unittest
from types import SimpleNamespace

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_joint.compiler import body_digest
from repro.recovery_policy_learning.model import fit, features, packed, pl_policy_predict, pl_policy_choose
from repro.recovery_policy_learning.compiler import application


def samples(body, baseline, suffix='simple', prefix='simple', value=.3, used=0):
    return [{'schema': 'recovery-policy-relative-label-v1', 'split': 'development', 'phase': 'train',
             'id': f'c{i}/p1', 'cluster': f'c{i}', 'action': 'check', 'probe_monitor': 'True',
             'body_sha256': body_digest(body), 'prefix_policy': prefix, 'suffix_policy': suffix,
             'continuation_policy': 'policy-relative-'+suffix, 'baseline_body_sha256': body_digest(baseline['repair_body']),
             'baseline_monitor': baseline['monitor_expression'], 'features': [0., .8, .4, 0., 0., .1, .5, .5, 0.],
             'repair_invocations_before': used, 'value': value, 'evidence_sha256': 'a'*64} for i in range(2)]


class PolicyLearningTests(unittest.TestCase):
    def setUp(self):
        self.base = {'repair_body': 'return result', 'monitor_expression': 'not result.reached'}

    def test_continuation_contract_and_development_split_cannot_be_mixed(self):
        data = samples('return result', self.base)
        for key, value in (('suffix_policy', 'none'), ('prefix_policy', 'none'), ('split', 'gate'),
                           ('phase', 'validation'), ('continuation_policy', 'none')):
            changed = copy.deepcopy(data)
            changed[1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                fit(changed, body_digest('return result'))

    def test_same_state_has_different_values_for_different_recovery_budgets(self):
        data = samples('return result', self.base, used=0, value=.8)
        second = samples('return result', self.base, used=1, value=-.2)
        for s in second:
            s['id'] += '/later'
        model = fit(data+second, body_digest('return result'))
        x = data[0]['features']
        self.assertGreater(pl_policy_predict(packed(model), features(x, 0))['mean_effect'], 0)
        self.assertLess(pl_policy_predict(packed(model), features(x, 1))['mean_effect'], 0)
        self.assertEqual(pl_policy_choose([packed(model)], features(x, 0), 0, True), 0)
        self.assertEqual(pl_policy_choose([packed(model)], features(x, 1), 0, True), -1)
        self.assertEqual(pl_policy_choose([packed(model)], features(x, 2), 0, True), -1)

    def test_unsupported_active_baseline_is_retained(self):
        data = samples('return result', self.base, value=-.5)
        model = packed(fit(data, body_digest('return result')))
        x = features(data[0]['features'], 1)
        self.assertFalse(pl_policy_predict(model, x)['supported'])
        self.assertEqual(pl_policy_choose([model], x, 0, True), 0)
        self.assertEqual(pl_policy_choose([model], x, 0, False), -1)

    def test_scene_weighting_is_unchanged_by_duplicate_points_in_one_scene(self):
        data = samples('return result', self.base)
        data[0]['value'], data[1]['value'] = .8, -.2
        more = copy.deepcopy(data)
        for i in range(5):
            extra = copy.deepcopy(data[0]); extra['id'] += '/'+str(i); more.append(extra)
        a = fit(data, body_digest('return result'), max_depth=0)
        b = fit(more, body_digest('return result'), max_depth=0)
        self.assertAlmostEqual(a['tree']['mean_effect'], b['tree']['mean_effect'])

    def test_real_source_compiles_and_monitor_choice_survives_native_counter_increment(self):
        root = ROOT/'runs/recovery-refined-body-prefix-v1-20261115'
        if not (root/'objects.json').exists():
            self.skipTest('native source fixture unavailable')
        objects, parent = read(root/'objects.json'), read(root/'parents/0.json')
        entries = []
        for body in objects['bodies']:
            if body['id'] not in ('fixed_simple', 'fixed_historical', 'matched_0', 'matched_1'):
                continue
            value = .8 if body['id'] == 'matched_0' else .1
            data = samples(body['body'], objects['base']['pair'], value=value)
            entries.append({'id': body['id'], 'body': body['body'], 'model': fit(data, body_digest(body['body']))})
        app = application(parent, objects['base'], {'path': 'test', 'sha256': 'a'*64}, entries, candidate_id='policy_test')
        self.assertEqual(app['program']['max_episode_steps'], parent['max_episode_steps'])
        for pid in (1, 2):
            other = read(root/'parents'/f'{pid}.json')
            compiled = application(other, objects['base'], {'path': 'test', 'sha256': 'a'*64}, entries, candidate_id='policy_test')
            self.assertEqual(compiled['program']['max_episode_steps'], other['max_episode_steps'])
        header = ast.parse(app['program']['candidate']['cells'][0]['code'])
        names = {'pl_policy_predict', 'pl_policy_choose', 'pl_monitor'}
        nodes = [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name in names]
        init = [n for n in header.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in ('pl_policy_models', 'pl_policy_selected')]
        scope = {'pl_repair_count': [0], 'json': __import__('json'), 'print': lambda *a: None}
        exec(compile(ast.Module(body=init+nodes, type_ignores=[]), '<compiled-policy>', 'exec'), scope)
        state = SimpleNamespace(arm=0, terminated=False, truncated=False, world_scale=1., n_arms=1)
        previous = SimpleNamespace(holding=False, steps_left=30)
        result = SimpleNamespace(reached=False, terminated=False, truncated=False, steps_used=4, final_dist=.004)
        self.assertTrue(scope['pl_monitor'](state, previous, result, [0, 0, 0], 1, 0, None, None, .01, .1, 5, 25))
        selected = scope['pl_policy_selected'][0]
        self.assertEqual(app['policy_relative_portfolio']['entries'][selected]['id'], 'matched_0')
        scope['pl_repair_count'][0] += 1
        self.assertEqual(scope['pl_policy_selected'][0], selected)
        repair = next(n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == 'pl_repair')
        self.assertFalse(any(isinstance(n, ast.Name) and n.id == 'pl_repair_count' for n in ast.walk(repair)))
        self.assertNotIn('joint_recovery', app)


if __name__ == '__main__':
    unittest.main()
