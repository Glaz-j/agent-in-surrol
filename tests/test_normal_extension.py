import unittest
import repro.code_as_action
from repro.normal_extension.protocol import cases
from repro.confirmation.protocol import cases as original_cases, ARMS
from repro.paired.suite import TASKS
from repro.confirmation.episode import run as original_run
from repro.normal_extension.episode import run as extension_run


class ExtensionTests(unittest.TestCase):
    def test_union_is_exactly_balanced_without_reruns(self):
        old=[c for c in original_cases('confirmation') if c['condition']=='clean' and c['policy'] in ARMS]
        new=cases()
        self.assertEqual(len(new),700)
        self.assertTrue({c['id'] for c in old}.isdisjoint(c['id'] for c in new))
        actual={(c['source'],c['task'],c['seed'],c['policy']) for c in old+new}
        self.assertEqual(len(old+new),1500)
        self.assertEqual(actual,{(s,t,k,a) for s in (0,1,2) for t in TASKS for k in range(1000,1010) for a in ARMS})
        self.assertTrue(all(c['configuration']['model_call_cap']==0 and c['condition']=='clean' for c in new))

    def test_entry_uses_the_exact_original_runtime(self):
        self.assertIs(extension_run,original_run)

    def test_original_matrix_and_stage_guard_survive(self):
        self.assertEqual(len(original_cases('confirmation')),1584)
        with self.assertRaises(ValueError): cases('confirmation')


if __name__=='__main__': unittest.main()
