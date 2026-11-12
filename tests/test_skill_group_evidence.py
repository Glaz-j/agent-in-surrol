import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import write_new
from repro.skill_group_learning.evidence import paired_sample, select_candidate, public_feedback


class GroupEvidenceTests(unittest.TestCase):
    def rows(self):
        r = {'success': False, 'env_steps': 3, 'public_state_queries': 2, 'model_tokens': 0}
        return ({'valid': True, 'result': r, 'receipt': {'id': 'control'}, 'result_path': 'control/result.json', 'model_wall_s': 0.},
                {'valid': True, 'result': {**r, 'success': True}, 'receipt': {'id': 'probe'}, 'result_path': 'probe/result.json', 'model_wall_s': 0.})

    def test_pair_requires_matching_pre_intervention_physics_and_one_changed_group(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            write_new(root/'control/actions.json', [{'applied': [0]}, {'applied': [1]}, {'applied': [2]}])
            write_new(root/'probe/actions.json', [{'applied': [0]}, {'applied': [1]}, {'applied': [3]}])
            control, probe = self.rows()
            point = {'index': 0, 'version': 'original', 'features': [0.]*16, 'step': 2, 'group': {'scope': 'psm'}}
            tested = {'entry': [{**point, 'version': 'v'}], 'dispatch': [{'index': 0, 'version': 'v', 'method': 'move_to', 'applied': True}], 'return': []}
            ref = {'entry': [point], 'dispatch': [], 'return': []}
            case, version = {'id': 'c', 'cluster': 'one_scene'}, {'id': 'v', 'scope': 'psm'}
            with patch('repro.skill_group_learning.evidence.pair_check'), patch('repro.skill_group_learning.evidence.group_events', side_effect=[ref, tested]):
                sample, reason = paired_sample(root, case, version, point, control, probe, 'fixture')
            self.assertIsNone(reason)
            self.assertEqual((sample['value'], sample['body_attempts'], sample['body_returns']), (1., 1, 0))
            (root/'probe/actions.json').write_text('[{"applied":[9]},{"applied":[1]},{"applied":[3]}]', encoding='utf-8')
            with patch('repro.skill_group_learning.evidence.pair_check'), patch('repro.skill_group_learning.evidence.group_events', side_effect=[ref, tested]):
                with self.assertRaisesRegex(ValueError, 'physical prefix'):
                    paired_sample(root, case, version, point, control, probe, 'fixture')

    def test_structural_reuse_cannot_compensate_for_lost_task_success(self):
        failed, success = self.rows()
        metric = {'paired_improved_control_episodes': 0, 'interfaces_shared_across_programs': 0,
                  'probed_source_action_calls': 5, 'compressed_native_source_bytes': 1000}
        attractive = {**metric, 'paired_improved_control_episodes': 100, 'interfaces_shared_across_programs': 100,
                      'probed_source_action_calls': 1, 'compressed_native_source_bytes': 1}
        selected = select_candidate({'good': {'c': success}, 'bad': {'c': failed}}, {'c': success},
                                    {'good': metric, 'bad': attractive}, {'good': 100., 'bad': 1.})
        self.assertEqual(selected['selected'], 'good')
        selected = select_candidate({'good': {'c': success}}, {'c': success}, {'good': metric}, {'good': None})
        self.assertIsNone(selected['selected'])

    def test_feedback_cannot_relabel_a_held_out_case_as_development(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            dev = {'id': 'dev', 'split': 'development', 'seed': 1}
            held = {'id': 'test', 'split': 'evaluation', 'seed': 2}
            write_new(root/'manifest.json', {'cases': [dev, held]})
            with self.assertRaisesRegex(ValueError, 'not a frozen development input'):
                public_feedback(root, [{**held, 'split': 'development'}], {})
            _, row = self.rows()
            row['result_path'] = 'evaluation/case/result.json'
            with self.assertRaisesRegex(ValueError, 'outside development'):
                public_feedback(root, [dev], {'dev': row})


if __name__ == '__main__': unittest.main()
