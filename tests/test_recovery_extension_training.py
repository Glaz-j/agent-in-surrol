import copy
import unittest

from repro.recovery_extension.training import merge
from repro.recovery_joint.applicability import fit
from repro.recovery_joint.compiler import body_digest
from repro.recovery_refinement.domain import cases
from tests.test_recovery_joint import sample


FIT = {'max_depth': 3, 'min_leaf_clusters': 2, 'margin': 0.}


def fixture():
    tasks = ('NeedlePick', 'PegTransfer', 'BiPegTransfer', 'NeedleReach', 'NeedlePick',
             'GauzeRetrieve', 'PegTransfer', 'NeedleRegrasp', 'BiPegTransfer',
             'ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack')
    plan = cases({i: {'task': task, 'max_episode_steps': 50} for i, task in enumerate(tasks)})
    body = 'return result'
    h = body_digest(body)
    groups, records = {}, {}
    for phase in ('prefix', 'extension'):
        rows = []
        for c in plan:
            if c['phase'] != phase:
                continue
            row = sample(len(rows), c['cluster'], 1., .2)
            row.update(id=f'body-{h}/{c["id"]}/0/check', body_sha256=h)
            rows.append(row)
        groups[phase] = {'candidate': rows}
        records[phase] = {'candidate': {'status': 'fitted', 'body_sha256': h, 'model': fit(rows, h, **FIT),
                                        'retained_samples': len(rows), 'excluded_samples': 0,
                                        'controls': {c['id']: {'valid': True} for c in plan if c['phase'] == phase},
                                        'native_attempts': 2*len(rows)}}
    return {'bodies': [{'id': 'candidate', 'body': body}]}, plan, records, groups


class ExtensionTrainingTests(unittest.TestCase):
    def call(self, objects, plan, records, groups):
        return merge(objects, plan, records['prefix'], groups['prefix'], records['extension'], groups['extension'], FIT)

    def test_exact_two_plus_eight_seed_labels_are_preserved_and_refitted(self):
        objects, plan, records, groups = fixture()
        before = copy.deepcopy(groups)
        combined, samples = self.call(objects, plan, records, groups)
        self.assertEqual(samples['candidate'], before['prefix']['candidate']+before['extension']['candidate'])
        self.assertEqual(groups, before)
        self.assertEqual(combined['candidate']['clusters'], 30)
        self.assertEqual(combined['candidate']['model']['fit']['samples'], 30)
        self.assertEqual(combined['candidate']['new_native_attempts'], 0)

    def test_test_case_or_another_bodys_labels_are_rejected(self):
        for mode in ('screening', 'wrong_body', 'wrong_cluster'):
            objects, plan, records, groups = fixture()
            row = groups['extension']['candidate'][0]
            if mode == 'screening':
                case = next(c for c in plan if c['phase'] == 'screening')
                row['id'] = f'body-{row["body_sha256"]}/{case["id"]}/0/check'
            elif mode == 'wrong_body':
                row['body_sha256'] = 'a'*64
            else:
                row['cluster'] = 'different_scene'
            with self.assertRaises(ValueError):
                self.call(objects, plan, records, groups)

    def test_incomplete_extension_cannot_silently_refit_from_valid_subset(self):
        objects, plan, records, groups = fixture()
        records['extension']['candidate'].update(status='incomplete_training', model=None)
        groups['extension']['candidate'].pop()
        combined, samples = self.call(objects, plan, records, groups)
        self.assertEqual(combined['candidate']['status'], 'incomplete_training')
        self.assertIsNone(combined['candidate']['model'])
        self.assertEqual(len(samples['candidate']), 29)

    def test_missing_scene_and_changed_phase_fit_are_rejected(self):
        objects, plan, records, groups = fixture()
        r = records['extension']['candidate']
        r['controls'].pop(next(iter(r['controls'])))
        with self.assertRaisesRegex(ValueError, 'planned scene'):
            self.call(objects, plan, records, groups)
        objects, plan, records, groups = fixture()
        groups['prefix']['candidate'][0]['value'] = -.5
        with self.assertRaisesRegex(ValueError, 'model or sample accounting'):
            self.call(objects, plan, records, groups)


if __name__ == '__main__':
    unittest.main()
