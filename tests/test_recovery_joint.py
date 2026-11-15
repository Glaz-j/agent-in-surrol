import copy
import math
from types import SimpleNamespace
import unittest

from repro.program_learning.artifacts import ROOT, read, seal
from repro.adaptive_monitor.proposal import compile_candidate
from repro.recovery_joint import applicability
from repro.recovery_joint.compiler import application, body_digest, candidate, validate_body
from repro.recovery_joint.proposal import validate_population

BODY = 'return result'
HASH = body_digest(BODY)


def sample(index, cluster, residual, value, *, remaining=.6):
    return {'id': str(index), 'cluster': cluster, 'body_sha256': HASH,
            'action': 'check', 'probe_monitor': 'True', 'continuation_policy': 'none', 'evidence_sha256': 'evidence-'+str(index),
            'features': [0., .5, residual, 0., 0., .1, remaining, .5, 0.], 'value': value}


def samples():
    return [sample(i*2+j, str(i), residual, value)
            for i in range(3) for j, (residual, value) in enumerate(((.1, -.1), (2., .8)))]


def monitor_env(features):
    remaining = features[6]*50
    return {'result': SimpleNamespace(reached=bool(features[0]), steps_used=features[1]*10,
                                     final_dist=features[2]*.01*5, terminated=False, truncated=False),
            'previous': SimpleNamespace(holding=bool(features[4]), steps_left=remaining+features[5]*50),
            'state': SimpleNamespace(world_scale=5., n_arms=int(features[7]*2),
                                     arm=0, terminated=False, truncated=False),
            'gripper': -1 if features[3] else 1, 'cap': 10, 'budget': remaining, 'arm': 0}


class ApplicabilityTests(unittest.TestCase):
    def test_recovery_cannot_read_hidden_identity_evaluator_or_source_globals(self):
        for body in ('value = state.success\nreturn result', 'value = state.task\nreturn result',
                     'value = ev_last[0]\nreturn result', 'value = source_object\nreturn result'):
            with self.assertRaises(ValueError):
                validate_body(body)
        validate_body('state = robo.state(arm=arm)\nreturn result')

    def test_model_proposal_rejects_duplicate_behavior_and_used_identifiers(self):
        def body(identifier, code):
            return {'id': identifier, 'rationale': 'test', 'repair_body': code, 'failure_boundary': 'test'}
        p = {'bodies': [body('first', BODY), body('second', BODY)]}
        with self.assertRaises(ValueError):
            validate_population(p)
        p['bodies'][1]['repair_body'] = '# same behavior\nreturn result\n'
        with self.assertRaises(ValueError):
            validate_population(p)
        p['bodies'][1]['repair_body'] = 'state = robo.state(arm=arm)\nreturn result'
        self.assertEqual(validate_population(p), p)
        with self.assertRaises(ValueError):
            validate_population(p, used_ids=['first'])

    def test_effects_separate_beneficial_and_harmful_regions(self):
        m = applicability.fit(samples(), HASH)
        self.assertFalse(applicability.predict(m, samples()[0]['features'])['intervene'])
        self.assertTrue(applicability.predict(m, samples()[1]['features'])['intervene'])
        self.assertEqual(m['fit']['clusters'], 3)

    def test_one_scene_with_many_probes_does_not_dominate(self):
        rows = [sample(i, 'many', 1, 1.) for i in range(100)]
        rows += [sample(100, 'other1', 1, -.75), sample(101, 'other2', 1, -.75)]
        m = applicability.fit(rows, HASH, max_depth=0)
        self.assertAlmostEqual(m['tree']['mean_effect'], -1/6)
        self.assertFalse(m['tree']['intervene'])

    def test_reject_mixed_body_or_incompatible_intervention_labels(self):
        for key, value in (('body_sha256', 'b'*64), ('action', 'repair'), ('probe_monitor', 'not result.reached'), ('continuation_policy', 'fixed')):
            rows = samples()
            rows[0][key] = value
            with self.assertRaises(ValueError):
                applicability.fit(rows, HASH)
        rows = samples()
        rows[0]['features'][2] = math.nan
        with self.assertRaises(ValueError):
            applicability.fit(rows, HASH)

    def test_compiled_monitor_matches_predictor_in_and_out_of_support(self):
        m = applicability.fit(samples(), HASH)
        expression = applicability.monitor_expression(m)
        for residual in (0., .1, .9, 1.05, 1.2, 2., 2.5, 3.):
            for remaining in (.1, .6, .9):
                features = sample(0, 'evaluation', residual, 0, remaining=remaining)['features']
                predicted = applicability.predict(m, features)['intervene']
                actual = eval(expression, {'__builtins__': {'float': float, 'bool': bool, 'min': min, 'max': max}}, monitor_env(features))
                self.assertEqual(predicted, actual, (residual, remaining))
        self.assertNotIn('index', expression)
        self.assertNotIn('task', expression)

    def test_compiler_freezes_actions_and_layout_and_binds_body(self):
        base = {'pair': {'id': 'base', 'rationale': 'test', 'policy_rules': [],
                         'monitor_expression': 'True', 'repair_body': BODY, 'failure_boundary': 'test'},
                'layout': {'priority_expression': '1', 'max_new_boundaries': 2}}
        original = copy.deepcopy(base)
        m = applicability.fit(samples(), HASH)
        c = candidate(base, body=BODY, candidate_id='learned', model=m)
        self.assertEqual(base, original)
        self.assertEqual(c['layout'], base['layout'])
        self.assertEqual(c['pair']['policy_rules'], base['pair']['policy_rules'])
        with self.assertRaises(ValueError):
            candidate(base, body=BODY+'\n', candidate_id='bad', model=m)
        with self.assertRaises(ValueError):
            candidate(base, body=BODY, candidate_id='bad', model=m, fixed_monitor='True')

    def test_tampered_feature_index_rejected_even_when_resealed(self):
        m = applicability.fit(samples(), HASH)
        m.pop('sha256')
        m['tree']['feature'] = 8
        with self.assertRaises(ValueError):
            applicability.monitor_expression(seal(m))

    def test_multistep_body_and_tree_compile_without_changing_real_source_cells(self):
        prior = ROOT/'runs/recovery-winner-ablation-pilot-v1-20261115'
        if not (prior/'plans.json').exists():
            self.skipTest('native parent fixture unavailable')
        base = read(prior/'plans.json')['actions_simple']['candidate']
        body = '''if result is None or target is None or budget < 2:
    return result
result = robo.move_to(target, gripper=gripper, arm=arm, max_steps=1)
state = robo.state(arm=arm)
if state.steps_left > 0 and not state.terminated and not state.truncated:
    result = robo.move_to(target, gripper=gripper, arm=arm, max_steps=1)
return result'''
        rows = samples()
        for row in rows:
            row['body_sha256'] = body_digest(body)
        model = applicability.fit(rows, body_digest(body))
        ref = {'path': 'tests/test_recovery_joint.py', 'sha256': 'a'*64}
        for pid in range(3):
            parent = read(prior/'parents'/f'{pid}.json')
            original = compile_candidate(parent, base, ref)
            app = application(parent, base, ref, body=body, candidate_id='multistep_test', model=model)
            self.assertEqual(original['program']['candidate']['cells'][1:], app['program']['candidate']['cells'][1:])
            self.assertEqual(original['layout'], app['layout'])
            self.assertEqual(app['joint_recovery']['body_sha256'], body_digest(body))


if __name__ == '__main__':
    unittest.main()
