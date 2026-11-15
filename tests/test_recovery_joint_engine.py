from pathlib import Path
import tempfile
import unittest

from repro.program_learning.artifacts import write_new
from repro.recovery_joint.engine import probe_plan


class JointProbePlanTests(unittest.TestCase):
    def test_exhausts_reachable_points_without_success_filter_or_six_step_cutoff(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            controls, cases = {}, []
            for cid, success in (('already_successful', True), ('failed_control', False)):
                cases.append({'id': cid})
                controls[cid] = {'valid': True, 'result_path': cid+'/result.json', 'result': {'success': success}}
                for i, remaining, allowed in ((0, 10, True), (1, 2, True), (2, 0, False)):
                    write_new(root/cid/'allocation/decisions'/f'{i:03d}.json',
                              {'checkpoint': {'index': i, 'allowed': allowed, 'remaining': remaining}})
            plan = probe_plan(root, cases, controls)
            self.assertEqual([(p['case']['id'], p['point']['index']) for p in plan],
                             [('already_successful', 0), ('already_successful', 1), ('failed_control', 0), ('failed_control', 1)])
            self.assertTrue(all(p['policy']['action'] == 'check' and p['policy']['max_model_calls'] == 0 for p in plan))

    def test_invalid_control_stays_unusable_and_missing_case_is_rejected(self):
        controls = {'bad': {'valid': False, 'result_path': 'bad/result.json'}}
        self.assertEqual(probe_plan(Path('.'), [{'id': 'bad'}], controls), [])
        with self.assertRaises(ValueError):
            probe_plan(Path('.'), [{'id': 'missing'}], controls)


if __name__ == '__main__':
    unittest.main()
