"""Exercise the reconstruction gate and preservation of terminal inventory checks."""
from types import SimpleNamespace
import unittest

from tests import test_skill_factorial_calibration_closure as factorial_tests
from scripts.report_skill_group_continual_closure import admit_episode


class ContinualClosureTests(factorial_tests.ClosureTests):
    def instance(self):
        return SimpleNamespace(out=self.root, episodes={self.relative},
                               verified={self.relative}, jobs={self.job}, auxiliary=set())

    def test_requires_semantic_reconstruction(self):
        obj = self.instance()
        obj.episodes.clear()
        with self.assertRaisesRegex(ValueError, 'reconstructed and verified'):
            admit_episode(obj, self.relative)
        self.assertEqual(obj.auxiliary, set())

    def test_requires_snapshot_verification(self):
        obj = self.instance()
        obj.verified.clear()
        with self.assertRaisesRegex(ValueError, 'reconstructed and verified'):
            admit_episode(obj, self.relative)

    def test_requires_reconstructed_job(self):
        obj = self.instance()
        obj.jobs.clear()
        with self.assertRaisesRegex(ValueError, 'job was not reconstructed'):
            admit_episode(obj, self.relative)

    def test_preserves_unexplained_file_failure(self):
        obj = self.instance()
        rogue = self.dest/'rogue.json'
        rogue.write_text('{}')
        admitted = admit_episode(obj, self.relative)
        self.assertTrue(admitted)
        self.assertEqual(set(self.root.rglob('*.json')) - {self.root/p for p in obj.auxiliary}, {rogue})
        # This is the unchanged terminal inventory predicate in the base auditor.
        self.assertFalse(set((self.root/'calibration').rglob('*.json')) <= {self.root/p for p in obj.auxiliary})

    def test_noncalibration_episode_does_not_expand_inventory(self):
        obj = self.instance()
        self.assertEqual(admit_episode(obj, 'evaluation/original/case'), set())
        self.assertEqual(obj.auxiliary, set())


if __name__ == '__main__':
    unittest.main()
