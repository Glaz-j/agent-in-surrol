import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.analyze_adaptive_monitor_factorial import summary, group_costs, checked_audit, ROOT
from repro.program_learning.artifacts import write_new, sha, seal


class FinalAnalysisTests(unittest.TestCase):
    def test_failed_and_invalid_runs_keep_cost_and_unknown_usage(self):
        rows = [{'valid': True, 'result': {'success': False, 'env_steps': 50, 'public_state_queries': 4,
                 'model_calls': 1, 'model_tokens': 12, 'unknown_model_costs': 1}},
                {'valid': False, 'result': {'success': True, 'env_steps': 7}},
                {'valid': False, 'result': None}]
        s = summary(rows)
        self.assertEqual((s['episodes'], s['valid'], s['successes']), (3, 1, 0))
        self.assertEqual((s['known_steps'], s['unknown_steps_episodes']), (57, 1))
        self.assertEqual((s['known_model_tokens'], s['unknown_model_tokens_episodes'], s['unknown_model_cost_episodes']), (12, 2, 1))

    def test_disjoint_groups_include_rejected_models_and_invalid_physics(self):
        a = {'episode_rows': [{'path': 'development/A/case', 'valid': False, 'steps': 8, 'queries': None}],
             'model_results': [{'path': 'search/A/round0/proposal', 'status': 'invalid_proposal', 'tokens': None, 'wall_s': 3.}],
             'physical_attempts': 1, 'model_attempts': 1, 'known_tokens': 0, 'unknown_token_attempts': 1}
        c = group_costs(a)
        self.assertEqual(c['development/A']['invalid'], 1)
        self.assertEqual(c['development/A']['unknown_queries'], 1)
        self.assertEqual(c['search/A']['unknown_token_attempts'], 1)
        a['model_attempts'] = 2
        with self.assertRaisesRegex(ValueError, 'resource attribution'): group_costs(a)

    def test_changed_matrix_cannot_reuse_an_unchanged_final_audit(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            m = seal({'schema': 'fixture'})
            write_new(root/'manifest.json', m)
            write_new(root/'results.json', {'status': 'finished'})
            path = root/'matrices/evaluation/original.json'
            write_new(path, {'case': {'success': False}})
            auditor = 'report_adaptive_monitor_factorial.py'
            a = {'audit_valid': True, 'complete_valid': True, 'results_sha256': sha(root/'results.json'),
                 'manifest_sha256': m['sha256'], 'auditor_sha256': sha(ROOT/'scripts'/auditor),
                 'matrix_sha256': {'matrices/evaluation/original.json': sha(path)}}
            write_new(root/'audit.json', a)
            self.assertEqual(checked_audit(root, root/'audit.json', auditor), a)
            path.write_text(json.dumps({'case': {'success': True}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'matrix changed'): checked_audit(root, root/'audit.json', auditor)


if __name__ == '__main__': unittest.main()
