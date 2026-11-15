import copy
import unittest
from repro.program_learning.artifacts import ROOT, read
from repro.recovery_grasp_refinement.packing import pack, unpack
from repro.recovery_grasp_refinement.feedback import payload, TOOL


class RefinementFeedback(unittest.TestCase):
    def data(self):
        value = read(ROOT/'runs/recovery-grasp-synthesis-v1-20261116-002/feedback.json')
        value['previous'] = {'matched': {'own': 'matched-code'}, 'unfed': {'own': 'unfed-code'}}
        for case in value['cases']:
            case['first_round_candidates'] = {
                'executed': {'supported': True, 'qualified': True,
                    'trajectory': copy.deepcopy(case['xy_endpoint_control'])},
                'rejected': {'supported': False, 'reason': 'compilation rejected'}}
        return value

    def test_every_nested_failure_and_call_survives_sharing(self):
        cases = self.data()['cases']
        before = copy.deepcopy(cases); packed = pack(cases)
        self.assertEqual(unpack(packed), cases)
        self.assertEqual(before, cases)
        self.assertEqual(len(packed['cases']), 6)
        self.assertTrue(any(not c['xy_endpoint_control']['success'] for c in unpack(packed)))
        self.assertTrue(all(not c['first_round_candidates']['rejected']['supported'] for c in unpack(packed)))

    def test_unfed_has_only_own_revision_history_and_no_physical_outcomes(self):
        data = self.data(); matched = payload(data, True); unfed = payload(data, False)
        self.assertEqual(unfed['execution_feedback'], [])
        self.assertEqual(unfed['previous_iteration'], {'own': 'unfed-code'})
        self.assertEqual(matched['previous_iteration'], {'own': 'matched-code'})
        self.assertEqual(unpack(matched['execution_feedback']), data['cases'])
        for name in ('execution_feedback', 'previous_iteration'):
            matched.pop(name); unfed.pop(name)
        self.assertEqual(matched, unfed)

    def test_identifier_limit_is_exposed_in_request_schema(self):
        field = TOOL['function']['parameters']['properties']['programs']['items']['properties']['id']
        self.assertEqual(field['maxLength'], 40)
        self.assertEqual(field['pattern'], '^[a-z][a-z0-9_]{0,39}$')


if __name__ == '__main__': unittest.main()
