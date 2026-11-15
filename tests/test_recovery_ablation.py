"""Behavioral checks before spending native execution budget."""
import ast
import copy
from types import SimpleNamespace
import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.adaptive_monitor.engine import application
from repro.recovery_discovery.ablation import variants, ARMS
from scripts.run_recovery_ablation import PRIOR, cases_for
from scripts.report_recovery_ablation import paired
from scripts.run_monitor_runtime_preflight import FIELDS


class RecoveryAblationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior = ROOT/PRIOR
        cls.winner = read(cls.prior/'evaluation-plan.json')['random_search']['candidate']
        cls.plans = variants(cls.winner)

    def test_all_variants_compile_and_historical_source_is_exact(self):
        for pid in range(13):
            parent = read(self.prior/'parents'/f'{pid}.json')
            for arm in ARMS:
                with self.subTest(pid=pid, arm=arm):
                    app = application(parent, self.plans[arm]['candidate'], {'kind': 'test'})
                    self.assertIn('program', app)
                    if arm == 'full' and pid >= 3:
                        old = read(self.prior/'applications/evaluation/random_search'/f'{pid}.json')
                        self.assertEqual(app['program']['responses'], old['program']['responses'])
                    if arm == 'original':
                        self.assertEqual(app['program'], parent)
                    if arm in ('instrumented_original', 'actions_only') and 'layout' in app:
                        self.assertEqual(app['layout']['selected'], [])

    def test_single_body_and_layout_controls_preserve_other_fields(self):
        before = copy.deepcopy(self.winner)
        plans = variants(self.winner)
        self.assertEqual(before, self.winner)
        body = copy.deepcopy(plans['full_simple_body']['candidate'])
        body['pair']['repair_body'] = before['pair']['repair_body']
        self.assertEqual(body, before)
        for arm in ('full_original_layout', 'full_uniform_layout'):
            self.assertEqual(plans[arm]['candidate']['pair'], before['pair'])
        for arm in ('instrumented_original', 'recovery_only', 'simple'):
            self.assertEqual(plans[arm]['candidate']['pair']['policy_rules'], [])

    def test_compiled_simple_repair_preserves_target_and_respects_budget(self):
        parent = read(self.prior/'parents/0.json')
        app = application(parent, self.plans['simple']['candidate'], {'kind': 'test'})
        tree = ast.parse(app['program']['candidate']['cells'][0]['code'])
        function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'pl_repair')
        calls = []
        def move(target, **kwargs):
            calls.append((target, kwargs))
            return 'moved'
        ns = {'robo': SimpleNamespace(move_to=move)}
        exec(compile(ast.Module(body=[function], type_ignores=[]), '<compiled-repair>', 'exec'), ns)
        state = SimpleNamespace(terminated=False, truncated=False, arm=1)
        result = SimpleNamespace(reached=False, terminated=False, truncated=False)
        target = [1., 2., 3.]
        args = [state, state, result, target, -1, 1, None, None, .003, .02, 4]
        self.assertEqual(ns['pl_repair'](*args, 2), 'moved')
        self.assertEqual(calls, [(target, {'gripper': -1, 'arm': 1, 'target_yaw': None,
            'target_pitch': None, 'tol': .003, 'step_clip': .02, 'max_steps': 2})])
        ns['pl_repair'](*args, 20)
        self.assertEqual(calls[-1][1]['max_steps'], 6)
        count = len(calls)
        self.assertIs(ns['pl_repair'](*args, 0), result)
        result.reached = True
        self.assertIs(ns['pl_repair'](*args, 20), result)
        result.reached = False
        state.terminated = True
        self.assertIs(ns['pl_repair'](*args, 20), result)
        self.assertEqual(len(calls), count)

    def test_scene_pairing_rejects_mismatch_and_keeps_invalid_denominator(self):
        a = {'valid': True, 'result': {**dict.fromkeys(FIELDS, 'same'), 'success': False}}
        b = copy.deepcopy(a)
        b['result']['success'] = True
        result = paired({'a': a, 'b': {'valid': False}}, {'a': b, 'b': b})
        self.assertEqual((result['cases'], result['gains'], result['invalid_pairs']), (2, 1, 1))
        b['result']['initial_scene_sha256'] = 'different'
        with self.assertRaisesRegex(ValueError, 'paired state differs'):
            paired({'a': a}, {'a': b})

    def test_cohorts_keep_historical_and_new_seed_roles_separate(self):
        prior = read(self.prior/'manifest.json')
        old = cases_for('historical', prior)
        pilot = cases_for('pilot', prior)
        self.assertEqual(len(old), 220)
        self.assertEqual(len(pilot), 18)
        self.assertFalse({c['seed'] for c in old} & {c['seed'] for c in pilot})
        self.assertEqual({c['program'] for c in pilot}, {0, 1, 2})


if __name__ == '__main__': unittest.main()
