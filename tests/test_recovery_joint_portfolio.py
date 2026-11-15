from types import SimpleNamespace
import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_joint.applicability import fit
from repro.recovery_joint.compiler import body_digest
from repro.recovery_joint.portfolio import choose, compiled_dispatch, compile_portfolio
from tests.test_recovery_joint import monitor_env, sample


def entries():
    result = []
    for name, steps in (('left', 1), ('right', 2)):
        body = f'result = robo.move_to(target, gripper=gripper, arm=arm, max_steps={steps})\nreturn result'
        rows = []
        for cluster in range(3):
            for index, residual in enumerate((.1, 2.)):
                value = .8 if (residual < 1) == (name == 'left') else -.1
                row = sample(cluster*2+index, str(cluster), residual, value)
                row['body_sha256'] = body_digest(body)
                rows.append(row)
        result.append({'id': name, 'body': body, 'model': fit(rows, body_digest(body))})
    return result


class PortfolioTests(unittest.TestCase):
    def test_state_dependent_selection_and_compiled_dispatch_agree(self):
        models = entries()
        compiled = compiled_dispatch(models)
        for residual, expected in ((.1, 'left'), (2., 'right'), (10., None)):
            features = sample(0, 'evaluation', residual, 0)['features']
            self.assertEqual(choose(models, features), expected)
            env = monitor_env(features)
            calls = []
            def move(*args, **kwargs):
                calls.append(kwargs['max_steps'])
                return env['result']
            env.update(robo=SimpleNamespace(move_to=move), target=[0, 0, 0])
            scope = dict(env)
            # Generated repair bodies take their context as local arguments.
            argnames = ', '.join(env)
            exec('def dispatch('+argnames+'):\n'+'\n'.join('    '+line for line in compiled['repair_body'].splitlines()), scope)
            scope['dispatch'](**env)
            self.assertEqual(calls, [] if expected is None else [1 if expected == 'left' else 2])

    def test_equal_values_have_stable_order_and_wrong_body_is_rejected(self):
        models = entries()
        second = {**models[0], 'id': 'z_copy'}
        self.assertEqual(choose([second, models[0]], sample(0, 'evaluation', .1, 0)['features']), 'left')
        second = {**second, 'body': models[1]['body']}
        with self.assertRaises(ValueError):
            compiled_dispatch([models[0], second])

    def test_compiles_for_real_parent_without_changing_source_suffix(self):
        prior = ROOT/'runs/recovery-winner-ablation-pilot-v1-20261115'
        if not (prior/'plans.json').exists():
            self.skipTest('native fixture unavailable')
        base = read(prior/'plans.json')['actions_simple']['candidate']
        parent = read(prior/'parents/0.json')
        app = compile_portfolio(parent, base, {'path': 'tests/test_recovery_joint_portfolio.py', 'sha256': 'a'*64},
                                entries(), candidate_id='portfolio_test')
        original = read(prior/'prepared-applications/actions_simple/0.json')
        self.assertEqual(app['program']['candidate']['cells'][1:], original['program']['candidate']['cells'][1:])
        self.assertEqual([e['id'] for e in app['recovery_portfolio']['entries']], ['left', 'right'])


if __name__ == '__main__':
    unittest.main()
