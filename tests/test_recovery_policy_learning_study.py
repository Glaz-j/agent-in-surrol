import copy
import unittest
from pathlib import Path
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_policy_learning import study


class PolicyStudyTests(unittest.TestCase):
    def test_native_case_design_is_disjoint_and_budget_covers_all_libraries(self):
        root = ROOT/'runs/recovery-refined-body-prefix-v1-20261115'
        parents = {i: read(root/'parents'/f'{i}.json') for i in range(3)}
        cases = study.cases(parents)
        train = [c for c in cases if c['phase'] == 'train']
        gate = [c for c in cases if c['phase'] == 'gate']
        self.assertEqual((len(train), len(gate)), (6, 12))
        self.assertFalse({c['seed'] for c in train} & {c['seed'] for c in gate})
        self.assertEqual(len(study.ARMS), 14)
        self.assertEqual(2*len(train)+4*len(train)*3*(1+len(study.BODY_IDS))+len(gate)*len(study.ARMS), 684)
        for ids in study.LIBRARIES.values():
            self.assertEqual(ids[:2], ('fixed_simple', 'fixed_historical'))

    def test_sampling_keeps_low_budget_points_but_excludes_exhausted_repair_slots(self):
        points = [{'index': i, 'allowed': True, 'remaining': 2,
                   'features': [0., 1., 1., 0., 0., 0., .04, .5, 0.]} for i in range(4)]
        events = [{'checkpoint': 0, 'repair_invoked': True}, {'checkpoint': 1, 'repair_invoked': True}]
        row = {'valid': True, 'result': {'success': False}}
        with patch.object(study, 'points', return_value=points), patch.object(study, 'events', return_value=events):
            first = study.point_plan(Path('.'), [{'id': 'scene'}], {'scene': row}, 3)
            row['result']['success'] = True
            second = study.point_plan(Path('.'), [{'id': 'scene'}], {'scene': row}, 3)
        self.assertEqual(first, second)
        self.assertEqual([p['point']['index'] for p in first[0]['selected']], [0, 1])
        self.assertEqual([p['repair_invocations_before'] for p in first[0]['selected']], [0, 1])

    def test_complete_fit_cannot_omit_a_planned_pair(self):
        plan = [{'selected': [{'point': {'index': 0}}, {'point': {'index': 1}}]}]
        probes = [{'control': {'valid': True}, 'probe': {'valid': True}}]
        samples = [{'value': 1.}]
        with self.assertRaisesRegex(ValueError, 'disposition'):
            study.training_record('ss', 'a'*64, plan, {'scene': {'valid': True}}, probes, samples, {'model': True})
        record = study.training_record('ss', 'a'*64, plan, {'scene': {'valid': True}}, probes, samples, None)
        self.assertEqual(record['status'], 'incomplete_training')


if __name__ == '__main__':
    unittest.main()
