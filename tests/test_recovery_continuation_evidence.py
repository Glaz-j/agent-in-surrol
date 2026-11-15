import unittest
from repro.recovery_joint.applicability import fit as frozen_single_intervention_fit


class ContinuationEvidenceTests(unittest.TestCase):
    def test_policy_relative_labels_cannot_silently_enter_old_single_probe_fit(self):
        # Even the no-recovery suffix has a new reference: shared observations,
        # explicit skip and a possibly recovered prefix. Preserve that distinction.
        for suffix in ('none', 'simple'):
            sample = {'id': 'case/point/body', 'body_sha256': 'a'*64, 'action': 'check',
                      'probe_monitor': 'True', 'continuation_policy': 'policy-relative-'+suffix,
                      'evidence_sha256': 'b'*64, 'cluster': 'scene', 'features': [0.]*9, 'value': .2}
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, 'unmonitored continuation'):
                frozen_single_intervention_fit([sample], 'a'*64)


if __name__ == '__main__':
    unittest.main()
