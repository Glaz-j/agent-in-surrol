import unittest

from scripts.run_recovery_checkpoint_coverage import ROOT, eligible_probes, verify
from scripts.run_monitor_factorial import select_points
from repro.program_learning.artifacts import read


def point(index, *, allowed=True, remaining=10, two_arm=False):
    return {'index': index, 'allowed': allowed, 'remaining': remaining,
            'features': [1, 0, 0, 0, 0, 0, 0, 1 if two_arm else .5, 0]}


class CheckpointCoverageTests(unittest.TestCase):
    def test_low_budget_point_omitted_by_old_selector_is_retained(self):
        checkpoints = [point(0), point(1, remaining=2), point(2)]
        self.assertEqual([p['index'] for p in select_points(checkpoints, 2)], [0, 2])
        probes = eligible_probes(checkpoints)
        self.assertEqual([(p['point']['index'], p['action']) for p in probes],
                         [(i, action) for i in range(3) for action in ('check', 'repair')])

    def test_refresh_requires_two_arm_and_no_unavailable_intervention(self):
        checkpoints = [point(3, two_arm=True), point(1, allowed=False), point(2, remaining=0)]
        self.assertEqual([(p['point']['index'], p['action']) for p in eligible_probes(checkpoints)],
                         [(3, 'check'), (3, 'repair'), (3, 'refresh')])

    def test_duplicate_index_rejected_and_inputs_preserved(self):
        with self.assertRaises(ValueError):
            eligible_probes([point(1), point(1)])
        p = point(0)
        probes = eligible_probes([p])
        probes[0]['point']['features'][0] = 99
        self.assertEqual(p['features'][0], 1)
        self.assertEqual(probes[1]['point']['features'][0], 1)

    def test_frozen_plan_covers_all_controls_and_previously_missed_sites(self):
        out = ROOT/'runs/recovery-checkpoint-coverage-v1-20261115'
        if not (out/'manifest.json').exists():
            self.skipTest('historical coverage fixture not prepared')
        m = verify(out)
        entries, plan = read(out/'controls.json'), read(out/'plan.json')
        self.assertEqual(len(entries), 9)
        self.assertEqual(m['limits'], {'rollout': len(plan), 'model_call': 0})
        expected = {(cid, p['point']['index'], p['action'])
                    for cid, e in entries.items() for p in eligible_probes(e['checkpoints'])}
        actual = [(p['case_id'], p['point']['index'], p['action']) for p in plan]
        self.assertEqual(set(actual), expected)
        self.assertEqual(len(actual), len(expected))
        old = ROOT/'runs/recovery-missed-probe-diagnostic-v1-20261115/selected.json'
        for e in read(old):
            key = (e['case']['id'], e['point']['index'], 'check')
            self.assertIn(key, expected)
            self.assertNotIn(e['point']['index'], entries[e['case']['id']]['old_selected'])


if __name__ == '__main__':
    unittest.main()
