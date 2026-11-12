import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import write_new, read
from repro.skill_factorial_reachable.search import catalog, feedback_view, search_branch, calibrate_plan


def row(success=True, queries=1):
    return {'valid': True, 'result': {'success': success, 'env_steps': 2, 'public_state_queries': queries,
            'model_tokens': 0}, 'model_wall_s': 0.}


def record():
    return {'status': 'valid_candidate', 'candidate': {'id': 'seed', 'versions': [{'id': 'v', 'body': 'return original(args)'}],
            'structure': {'max_statements': 4}}, 'ref': {'source': 'fixture'}, 'best_fixed_version': 'v',
            'fixed': {'v': {'c': row()}}, 'fixed_scores': {'v': {'successes': 1}},
            'learned': {'c': row(False)}, 'learned_score': {'successes': 0},
            'model': {'models': {}, 'diagnostic_marker': 'joint_only'}, 'samples_path': 'samples.json',
            'metrics': {}, 'validation_resource_units': 4}


class SearchTests(unittest.TestCase):
    def test_A_feedback_excludes_learned_scores_and_competence(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            write_new(out/'training-context.json', {})
            write_new(out/'samples.json', [])
            r = record()
            with patch('repro.skill_factorial_reachable.search.public_feedback', return_value=[{'executed_source': ['huge runtime'], 'native_success': True}]):
                a = feedback_view(out, [], {'seed': r}, {'c': row()}, branch='A', round_index=0,
                                  fixed_structure=None, examples=1, chars=100)
                joint = feedback_view(out, [], {'seed': r}, {'c': row()}, branch='joint', round_index=0,
                                      fixed_structure=None, examples=1, chars=100)
            self.assertNotIn('competence_model', a['candidate_feedback'][0])
            self.assertNotIn('learned_score', a['candidate_feedback'][0])
            self.assertNotIn('executed_source', a['candidate_feedback'][0]['execution_evidence'][0])
            self.assertEqual(joint['candidate_feedback'][0]['competence_model'], r['model'])
            self.assertEqual(joint['candidate_feedback'][0]['learned_score']['successes'], 0)

    def test_version_ids_cannot_silently_change_bodies(self):
        a = record()
        b = copy.deepcopy(a)
        b['candidate']['versions'][0]['body'] = 'return None'
        with self.assertRaisesRegex(ValueError, 'identity changed'):
            catalog({'a': a, 'b': b})

    def test_joint_receives_actual_previous_generation_outcomes(self):
        seed = record()
        candidate = {**seed['candidate'], 'id': 'child'}
        child = {**seed, 'candidate': candidate, 'learned_score': {'successes': 3}}
        with patch('repro.skill_factorial_reachable.search.generate', side_effect=[([candidate], {'source': 'model'}), ([], None)]) as generation, \
             patch('repro.skill_factorial_reachable.search.acquire', return_value=child) as acquisition, \
             patch('repro.skill_factorial_reachable.search.select', return_value=child):
            result = search_branch(Path('/fixture'), {'rounds': 2}, [], {}, seed, branch='joint',
                                   fixed_structure=None, ledger=None, api_key='fixture')
        self.assertTrue(acquisition.call_args.kwargs['fit'])
        self.assertIs(result, child)
        self.assertEqual(generation.call_args_list[1].args[4]['child']['learned_score']['successes'], 3)

    def test_calibration_does_not_trade_old_success_for_new_success(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            write_new(out/'samples.json', [])
            r = record()
            original = {'old': row(True), 'new': row(False)}
            regress = {'old': row(False, 0), 'new': row(True, 0)}
            with patch('repro.skill_factorial_reachable.search.matrix', return_value=(regress, {})):
                plan = calibrate_plan(out, {'thresholds': [0.]}, [], original, r, name='B', ledger=None)
            self.assertIsNone(plan['candidate'])
            decision = read(out/'calibration/B/selection.json')
            self.assertEqual(decision['selected'], 'original')
            self.assertEqual(decision['scores']['0.0']['regressions'], 1)

    def test_postselection_stack_refits_from_A_samples(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            write_new(out/'samples.json', [{'evidence': 'only A'}])
            r = record()
            r['model'] = None
            with patch('repro.skill_factorial_reachable.search.fit_router', return_value={'models': {}}) as fit, \
                 patch('repro.skill_factorial_reachable.search.matrix', return_value=({'c': row()}, {})):
                calibrate_plan(out, {'thresholds': [0.]}, [], {'c': row()}, r, name='stack', ledger=None, refit=True)
            fit.assert_called_once_with([{'evidence': 'only A'}])
            self.assertTrue(read(out/'calibration/stack/model.json')['refit_after_A_selection'])


if __name__ == '__main__': unittest.main()
