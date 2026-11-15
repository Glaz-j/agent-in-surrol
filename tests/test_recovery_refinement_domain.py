from collections import Counter
import unittest

from repro.recovery_refinement.domain import cases, limits, TRAIN_SEEDS, ARMS


class RefinementDomainTests(unittest.TestCase):
    def test_full_plan_keeps_training_prefix_and_final_normal_denominator_separate(self):
        tasks = ('NeedlePick', 'PegTransfer', 'BiPegTransfer', 'NeedleReach', 'NeedlePick',
                 'GauzeRetrieve', 'PegTransfer', 'NeedleRegrasp', 'BiPegTransfer',
                 'ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack')
        parents = {i: {'task': task, 'max_episode_steps': 50} for i, task in enumerate(tasks)}
        plan = cases(parents)
        self.assertEqual(Counter(c['phase'] for c in plan),
                         {'prefix': 6, 'extension': 24, 'gate': 12, 'calibration': 18, 'screening': 220})
        training = [c for c in plan if c['split'] == 'development']
        self.assertEqual({c['seed'] for c in training}, set(TRAIN_SEEDS))
        self.assertEqual(len({c['id'] for c in plan}), len(plan))
        final = [c for c in plan if c['split'] == 'screening']
        self.assertEqual(Counter(c['condition_group'] for c in final), {'clean': 100, 'strong': 60, 'additional': 60})
        groups = {split: {c['seed'] for c in plan if c['split'] == split}
                  for split in ('development', 'gate', 'calibration', 'screening')}
        for a in groups:
            for b in groups:
                if a != b:
                    self.assertFalse(groups[a] & groups[b])
        self.assertTrue(all(c['condition_group'] == 'clean' for c in final if c['program'] >= 9))

    def test_native_budget_includes_all_bodies_controls_probes_and_method_rows(self):
        budget = limits()
        self.assertEqual(len(ARMS), 6)
        self.assertEqual(budget['prefix'], 792)
        self.assertEqual(budget['full'], 5100)
        self.assertEqual(budget['prefix']+budget['extension'], budget['full'])


if __name__ == '__main__':
    unittest.main()
