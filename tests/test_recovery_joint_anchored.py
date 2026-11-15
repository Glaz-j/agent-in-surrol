import copy
from types import SimpleNamespace
import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_joint import anchored
from repro.recovery_joint.applicability import fit, predict
from repro.recovery_joint.compiler import body_digest
from tests.test_recovery_joint import sample, monitor_env


def entry(name, value, *, clusters=3, positive_clusters=None):
    body = f'result = robo.move_to(target, gripper=gripper, arm=arm, max_steps={1 if name == "base" else 2})\nreturn result'
    rows = []
    for i in range(clusters):
        y = value if positive_clusters is None or i < positive_clusters else -.01
        row = sample(i, str(i), 1., y)
        row['body_sha256'] = body_digest(body)
        rows.append(row)
    model = fit(rows, body_digest(body))
    return {'id': name, 'body': body, 'model': model,
            'support': anchored.build_support(model, rows)}, rows


class AnchoredTests(unittest.TestCase):
    def test_baseline_is_retained_when_unknown_even_with_optimistic_alternative(self):
        base, _ = entry('base', -.2)
        alternative, rows = entry('other', .8)
        for row in rows:
            row['features'][4] = 1.
        model = fit(rows, alternative['model']['body_sha256'])
        alternative.update(model=model, support=anchored.build_support(model, rows))
        x = rows[0]['features']
        self.assertTrue(anchored.prediction(model, alternative['support'], x)['intervene'])
        self.assertEqual(anchored.choose([base, alternative], x, baseline_id='base', baseline_active=True), 'base')
        self.assertEqual(anchored.choose([base, alternative], x, baseline_id='base', baseline_active=False), 'other')

    def test_known_negative_can_continue_but_rare_positive_cannot_override(self):
        base, rows = entry('base', -.2)
        rare, _ = entry('rare', .9, positive_clusters=1)
        x = rows[0]['features']
        self.assertGreater(rare['model']['tree']['mean_effect'], 0)
        self.assertFalse(rare['model']['tree']['intervene'])
        self.assertIsNone(anchored.choose([base, rare], x, baseline_id='base', baseline_active=True))
        base, rows = entry('base', 0.)
        self.assertEqual(anchored.choose([base, rare], x, baseline_id='base', baseline_active=True), 'base')

    def test_compiled_predicate_dispatch_and_pure_selection_agree(self):
        for base_value in (-.2, 0., .8):
            base, _ = entry('base', base_value)
            other, _ = entry('other', .8)
            entries = [other, base]
            compiled = anchored.compiled_dispatch(entries, baseline_id='base', baseline_monitor='not result.reached')
            for reached in (0., 1.):
                for holding in (0., 1.):
                    for residual in (1., 9.):
                        x = sample(0, 'evaluation', residual, 0)['features']
                        x[0], x[4] = reached, holding
                        expected = anchored.choose(entries, x, baseline_id='base', baseline_active=not bool(reached))
                        env = monitor_env(x)
                        calls = []
                        def move(*args, **kwargs):
                            calls.append(kwargs['max_steps'])
                            return env['result']
                        env.update(robo=SimpleNamespace(move_to=move), target=[0, 0, 0])
                        self.assertEqual(eval(compiled['monitor_expression'], {}, env), expected is not None)
                        scope = dict(env)
                        exec('def dispatch('+', '.join(env)+'):\n'+'\n'.join('    '+line for line in compiled['repair_body'].splitlines()), scope)
                        scope['dispatch'](**env)
                        self.assertEqual(calls, [] if expected is None else [1 if expected == 'base' else 2])
            env['result'] = None
            self.assertFalse(eval(compiled['monitor_expression'], {}, env))

    def test_support_is_bound_to_exact_body_model_samples(self):
        base, rows = entry('base', .8)
        changed = copy.deepcopy(rows)
        changed[0]['continuation_policy'] = 'fixed'
        with self.assertRaises(ValueError):
            anchored.build_support(base['model'], changed)
        other, _ = entry('other', .8)
        with self.assertRaises(ValueError):
            anchored.validate_support(other['model'], base['support'])
        with self.assertRaises(ValueError):
            anchored.build_support(base['model'], rows, min_clusters=1)

    def test_real_calibration_failure_is_missing_joint_context_not_global_range(self):
        pilot = ROOT/'runs/recovery-joint-pilot-v1-20261115'
        if not (pilot/'screening-plan.json').exists():
            self.skipTest('recorded native pilot fixture unavailable')
        spec = read(pilot/'screening-plan.json')['plans']['joint_learned']
        entries = []
        for e in spec['entries']:
            rows = read(pilot/'learning'/e['id']/'samples.json')
            entries.append({**e, 'support': anchored.build_support(e['model'], rows)})
        base = next(e for e in entries if e['id'] == 'fixed_simple')
        for condition in ('clean', 'strong'):
            case = f'calibration-p0-s1733-{condition}'
            path = pilot/'calibration/fixed_library_learned'/case/'allocation/decisions/003.json'
            x = read(path)['checkpoint']['features']
            self.assertTrue(predict(base['model'], x)['supported'])
            self.assertFalse(predict(base['model'], x)['intervene'])
            self.assertEqual(anchored.prediction(base['model'], base['support'], x)['context_clusters'], 0)
            self.assertEqual(anchored.choose(entries, x, baseline_id='fixed_simple', baseline_active=True), 'fixed_simple')
        rare = next(e for e in entries if e['id'] == 'generated_1')
        for row in read(pilot/'learning/generated_1/samples.json'):
            self.assertFalse(anchored.prediction(rare['model'], rare['support'], row['features'])['intervene'])

    def test_real_parent_compiles_without_source_suffix_or_layout_changes(self):
        prior = ROOT/'runs/recovery-winner-ablation-pilot-v1-20261115'
        if not (prior/'plans.json').exists():
            self.skipTest('recorded native parent fixture unavailable')
        base = read(prior/'plans.json')['actions_simple']['candidate']
        e, rows = entry('base', .8)
        e['body'] = base['pair']['repair_body']
        for row in rows:
            row['body_sha256'] = body_digest(e['body'])
        e['model'] = fit(rows, body_digest(e['body']))
        e['support'] = anchored.build_support(e['model'], rows)
        for pid in range(3):
            app = anchored.compile_portfolio(read(prior/'parents'/f'{pid}.json'), base,
                {'path': 'tests/test_recovery_joint_anchored.py', 'sha256': 'a'*64},
                [e], baseline_id='base', candidate_id='anchored_test')
            original = read(prior/'prepared-applications/actions_simple'/f'{pid}.json')
            self.assertEqual(app['program']['candidate']['cells'][1:], original['program']['candidate']['cells'][1:])
            self.assertEqual(app['layout'], original['layout'])
        wrong, _ = entry('base', .8)
        with self.assertRaises(ValueError):
            anchored.compile_portfolio(read(prior/'parents/0.json'), base, {}, [wrong],
                                       baseline_id='base', candidate_id='wrong_baseline')


if __name__ == '__main__':
    unittest.main()
