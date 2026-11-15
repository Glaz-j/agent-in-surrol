import unittest
from repro.recovery_binding_learning.feedback import dataset
from repro.recovery_binding_learning.proposal import evaluate
from repro.recovery_binding_learning.compiler import PARTIAL as OLD
from repro.recovery_binding_learning.baseline_revision import PARTIAL


class BaselineRevisionTests(unittest.TestCase):
    def test_original_control_operations_include_inline_observations(self):
        data=dataset();old_differences=[]
        for inputs,label,source in zip(data['inputs'],data['paired_outcomes'],data['provenance']):
            expected=label['branches'][1]['operations']
            self.assertEqual(evaluate(PARTIAL,inputs),expected)
            if evaluate(OLD,inputs)!=expected:
                old_differences.append(source['case'])
        self.assertEqual(old_differences,['p1-s1802-clean','p1-s1803-clean'])


if __name__=='__main__':unittest.main()
