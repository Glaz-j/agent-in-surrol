import copy
import unittest
from repro.program_learning.artifacts import ROOT, read
from scripts.analyze_grasp_refinement_controls import recovery_witnesses


class RecoveryWitnesses(unittest.TestCase):
    def record(self, task):
        proof = read(ROOT/'results/recovery-grasp-tolerance-control-v1-20261116/final-audit.json')
        cid = 'source-100-'+task+'-fault'
        row = next(r for r in proof['physical_recovery'] if r['arm'] == 'regrasp_xy' and r['case'] == cid)
        return ROOT/'runs/recovery-grasp-tolerance-control-v1-20261116/regrasp_xy'/cid, row['repairs']

    def test_repaired_single_arm_episode_has_physical_and_attachment_evidence(self):
        directory, repairs = self.record('PegTransfer')
        rows = recovery_witnesses(directory, repairs)
        self.assertEqual(sum(r['physical_steps'] for r in rows), 12)
        self.assertTrue(any(r['attachment_gains_at_call_boundaries'] for r in rows))
        self.assertEqual(rows[-1]['remaining_steps_after'], 8)

    def test_two_interventions_are_accounted_separately(self):
        directory, repairs = self.record('BiPegTransfer')
        rows = recovery_witnesses(directory, repairs)
        self.assertEqual([r['physical_steps'] for r in rows], [7, 6])
        self.assertLessEqual(rows[0]['end_step'], rows[1]['start_step'])

    def test_inconsistent_reported_interval_is_rejected(self):
        directory, repairs = self.record('PegTransfer'); broken = copy.deepcopy(repairs)
        broken[0]['repair_steps'] -= 1
        with self.assertRaises(ValueError): recovery_witnesses(directory, broken)


if __name__ == '__main__': unittest.main()
