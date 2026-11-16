import unittest
from repro.program_learning.artifacts import ROOT, read
from scripts.analyze_suffix_control_context import remaining_edited_uses


class RemainingContrastTests(unittest.TestCase):
    def test_real_source_lift_contrast_is_not_mistaken_for_a_future_read(self):
        root = ROOT/'runs/recovery-suffix-pair-parity-v1-20261116'
        for case in read(root/'manifest.json')['cases']:
            parent = read(root/'prepared/snapshot'/(case['id']+'.json'))['program']
            first = 1 if case['task'] == 'BiPegTransfer' else 2
            after_first = remaining_edited_uses(parent, case['allocation'], first)
            with self.subTest(source=case['id']):
                self.assertEqual(len(after_first), int(case['task'] == 'PegTransfer'))
                self.assertTrue(all(r['monitor_index'] > first for r in after_first))
                before_first = remaining_edited_uses(parent, case['allocation'], first-1)
                self.assertEqual(len(before_first), len(case['allocation']['uses']))

    def test_invalid_index_is_not_silently_treated_as_no_remaining_context(self):
        root = ROOT/'runs/recovery-suffix-pair-parity-v1-20261116'
        case = read(root/'manifest.json')['cases'][0]
        parent = read(root/'prepared/snapshot'/(case['id']+'.json'))['program']
        for index in (-1, 999, True):
            with self.subTest(index=index), self.assertRaises(ValueError):
                remaining_edited_uses(parent, case['allocation'], index)


if __name__ == '__main__': unittest.main()
