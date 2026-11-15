import copy
import unittest

from repro.program_learning.artifacts import digest
from repro.recovery_joint.compiler import body_digest
from repro.recovery_joint.applicability import fit
from repro.recovery_joint.feedback import views, request, FeedbackTooLarge, compact_view, expand_view


def fixture():
    cases = [{'id': 'train_'+str(i), 'program': 0, 'split': 'development', 'seed': 900+i} for i in range(2)]
    cases.append({'id': 'heldout_secret', 'program': 1, 'split': 'screening', 'seed': 999})
    objects = {'base': {'immutable': True}, 'bodies': [
        {'id': 'initial_a', 'body': 'return result', 'proposal_id': 'original_model_id'},
        {'id': 'initial_b', 'body': 'result = result\nreturn result'}]}
    records, probes = {}, {}
    for body in objects['bodies']:
        name, h = body['id'], body_digest(body['body'])
        controls, samples, group = {}, [], []
        for i, c in enumerate(cases[:2]):
            control = {'valid': True, 'receipt': {'control': i}, 'result': {
                'success': False, 'env_steps': 30, 'public_state_queries': 4, 'model_tokens': 0}}
            probe = {'valid': True, 'receipt': {'probe': i, 'body': name}, 'result': {
                'success': True, 'env_steps': 35, 'public_state_queries': 6, 'model_tokens': 0}}
            features = [0., .5, 2., 1., 0., .1, .5, .5, 0.]
            point = {'index': 1, 'step': 10, 'features': features, 'remaining': 40, 'allowed': True}
            sample = {'id': name+'/'+c['id'], 'cluster': c['id'], 'features': features, 'value': .955,
                      'body_sha256': h, 'action': 'check', 'probe_monitor': 'True', 'continuation_policy': 'none',
                      'evidence_sha256': digest({'control': control['receipt'], 'probe': probe['receipt']})}
            controls[c['id']] = control
            samples.append(sample)
            group.append({'case': c['id'], 'point': point, 'sample': sample, 'row': probe,
                          'excluded_reason': None, 'interventions': [{'fired': True, 'repair_invoked': True, 'steps': 5}]})
        records[name] = {'status': 'fitted', 'body_sha256': h, 'controls': controls,
                         'model': fit(samples, h), 'native_attempts': 4, 'retained_samples': 2, 'excluded_samples': 0}
        probes[name] = group
    return objects, cases, records, probes


class JointFeedbackTests(unittest.TestCase):
    def test_shared_site_context_and_no_new_feedback_information_boundary(self):
        objects, cases, records, probes = fixture()
        first = views(objects, {'0': ['robo.move_to(target)']}, 'public API', cases, records, probes)
        self.assertEqual(len(first['matched']['training_feedback']['sites']), 2)
        self.assertNotIn('training_feedback', first['no_new_feedback'])
        self.assertNotIn('heldout_secret', str(first))
        self.assertNotIn('seed', first['matched']['training_feedback'])
        self.assertIn('original_model_id', first['no_new_feedback']['used_candidate_ids'])
        # Outcomes, fit eligibility and models may change without changing the
        # no-new-feedback request, which sees the entire fixed initial library.
        changed_records = copy.deepcopy(records)
        changed_probes = copy.deepcopy(probes)
        changed_records['initial_b'].update(status='incomplete_training', model=None,
                                             retained_samples=1, excluded_samples=1)
        bad = changed_probes['initial_b'][1]
        bad.update(sample=None, excluded_reason='invalid_execution')
        bad['row']['valid'] = False
        second = views(objects, {'0': ['robo.move_to(target)']}, 'public API', cases, changed_records, changed_probes)
        self.assertEqual(request(first['no_new_feedback']), request(second['no_new_feedback']))
        trial = second['matched']['training_feedback']['body_evidence'][1]['trials'][1]
        self.assertIsNone(trial['utility_change'])
        self.assertIsNone(trial['probe']['success'])
        self.assertEqual(trial['excluded_reason'], 'invalid_execution')

    def test_rejects_foreign_body_labels_and_heldout_probes(self):
        objects, cases, records, probes = fixture()
        probes['initial_a'][0]['sample']['body_sha256'] = body_digest('return None')
        with self.assertRaisesRegex(ValueError, 'label contract'):
            views(objects, {}, '', cases, records, probes)
        objects, cases, records, probes = fixture()
        probes['initial_a'][0]['case'] = 'heldout_secret'
        with self.assertRaisesRegex(ValueError, 'non-development'):
            views(objects, {}, '', cases, records, probes)

    def test_rejects_truncated_or_rebound_training_model(self):
        objects, cases, records, probes = fixture()
        probes['initial_a'].pop()
        with self.assertRaisesRegex(ValueError, 'all exact-body samples'):
            views(objects, {}, '', cases, records, probes)

    def test_oversize_request_fails_without_dropping_unfavorable_trials(self):
        with self.assertRaises(FeedbackTooLarge):
            request({'context': 'x'*128001})

    def test_compaction_roundtrip_retains_all_failure_rows_and_precision(self):
        objects, cases, records, probes = fixture()
        view = views(objects, {}, '', cases, records, probes)['matched']
        # Diagnostic mutation tests the serialization contract, not a training
        # claim or a new simulator outcome.
        trials = view['training_feedback']['body_evidence'][0]['trials']
        trials[0]['utility_change'] = -0.19283746556473829
        trials[1]['excluded_reason'] = 'unknown_cost'
        trials[1]['utility_change'] = None
        packed = compact_view(view)
        self.assertEqual(expand_view(packed), view)
        self.assertEqual(len(packed['training_feedback']['body_evidence'][0]['trial_table']['rows']), 2)
        packed['training_feedback']['site_table']['rows'][0].pop()
        with self.assertRaisesRegex(ValueError, 'malformed row'):
            expand_view(packed)


if __name__ == '__main__':
    unittest.main()
