import copy
import unittest
from pathlib import Path

from repro.program_learning.artifacts import read, digest
from repro.recovery_distribution_feedback.packing import unpack
from repro.recovery_feedback_projection.projection import project
from repro.recovery_feedback_projection.validation import verify_projection

ROOT = Path(__file__).resolve().parents[1]


class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        full = read(ROOT/'results/recovery-failure-distribution-v1-20261116/complete-feedback.json')
        cls.source = unpack(full['model_payload']['execution_feedback'])
        cls.source_digest = digest(cls.source)
        cls.data, cls.report = project(cls.source)

    def test_whole_cohort_and_shared_clock_are_preserved(self):
        counts = verify_projection(self.source, self.data)
        self.assertEqual(counts, dict(cases=48, slots=192, valid_trajectories=184,
            unsupported=8, invalid=0, physical_intervals=1571, physical_steps=7602, paid_queries=2143))
        self.assertEqual(counts, self.report['coverage'])
        self.assertEqual(digest(self.source), self.source_digest)

    def test_corrupted_geometry_or_cost_is_rejected(self):
        for table, col in [('vectors', 0), ('trajectories', 1)]:
            bad = copy.deepcopy(self.data); bad[table][0][col] += 2000
            with self.assertRaises(ValueError): verify_projection(self.source, bad)

    def test_unsupported_cannot_get_a_synthetic_trajectory(self):
        bad = copy.deepcopy(self.data)
        slot = next(s for c in bad['cases'] for s in c[3] if not s[0])
        slot[4] = 0
        with self.assertRaises(ValueError): verify_projection(self.source, bad)

    def test_missing_paid_query_accounting_rejected(self):
        bad = copy.deepcopy(self.source)
        slot = next(s for s in bad[0]['controllers'].values() if s['supported'] and s['valid'])
        slot['trajectory']['observations'].pop()
        with self.assertRaises(ValueError): project(bad)


if __name__ == '__main__':
    unittest.main()
