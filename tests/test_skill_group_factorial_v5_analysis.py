import unittest
from scripts.analyze_skill_group_factorial_v5 import transfer_group, coverage


class GroupFactorialAnalysisTests(unittest.TestCase):
    def test_camera_fallback_does_not_masquerade_as_learned_transfer(self):
        trained = {'NeedlePick', 'PegTransfer', 'BiPegTransfer'}
        self.assertEqual(transfer_group('NeedlePick', trained), 'trained_task_new_source')
        self.assertEqual(transfer_group('GauzeRetrieve', trained), 'learner_new_manipulation_task')
        self.assertEqual(transfer_group('ECMReach', trained), 'camera_original_fallback')

    def test_attempts_returns_and_unknown_execution_remain_distinct(self):
        result = coverage([{'body_attempts': 2, 'body_returns': 1, 'group_entries': 3},
                           {'body_attempts': 0, 'body_returns': 0, 'group_entries': 2},
                           {'body_attempts': None, 'body_returns': None, 'group_entries': None}])
        self.assertEqual(result['episodes'], 3)
        self.assertEqual(result['episodes_with_body_attempt'], 1)
        self.assertEqual(result['body_attempts'], 2)
        self.assertEqual(result['body_returns'], 1)
        self.assertEqual(result['unknown_body_coverage_episodes'], 1)


if __name__ == '__main__': unittest.main()
