import unittest
from repro.effect_benchmark.protocol import cases,configuration,POLICIES
from repro.effect_recovery.suite import configuration as pilot
from repro.confirmation.program import ECM_TASKS
from repro.paired.suite import TASKS


class BenchmarkTests(unittest.TestCase):
    def test_exact_full_matrix(self):
        c=cases()
        self.assertEqual(len(c),900)
        self.assertEqual(len({r['id'] for r in c}),900)
        for s in (0,1,2):
            for a in POLICIES:
                rows=[r for r in c if r['source']==s and r['policy']==a]
                self.assertEqual({(r['task'],r['seed']) for r in rows},
                    {(t,k) for t in TASKS for k in range(1000,1010)})
    def test_camera_never_installs_gripper_middleware(self):
        for t in ECM_TASKS:
            for p in POLICIES:
                c=configuration(t,p)
                self.assertIsNone(c['effect_mode'])
                self.assertEqual((c['method'],c['factor'],c['model_call_cap']),('fixed',1.,0))
    def test_psm_resolved_controls_identical_to_pilot(self):
        for t in set(TASKS)-ECM_TASKS:
            for p in POLICIES:
                c=configuration(t,p)
                c.pop('effect_applicability')
                self.assertEqual(c,pilot(t,p))
    def test_no_undeclared_policy_or_task(self):
        for t,p in [('bad','effect'),('NeedlePick','online')]:
            with self.assertRaises(ValueError):configuration(t,p)


if __name__=='__main__':unittest.main()
