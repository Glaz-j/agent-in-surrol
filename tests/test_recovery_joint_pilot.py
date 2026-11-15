import copy
import json
from pathlib import Path
import tempfile
import unittest

from repro.program_learning.artifacts import read, write_new
from scripts.run_recovery_joint_pilot import (ROOT, PRIOR, make_cases, input_objects, fixed_specs,
    learned_specs, select_screen)
from scripts.report_recovery_joint_pilot import portfolio_events
from tests.test_recovery_joint_portfolio import entries
from tests.test_recovery_joint import sample


def row(success=True, steps=10, valid=True):
    return {'valid': valid, 'model_wall_s': 0., 'result': {'success': success, 'env_steps': steps,
            'public_state_queries': 2, 'model_tokens': 0, 'unknown_model_costs': 0}}


class JointPilotTests(unittest.TestCase):
    def test_split_is_disjoint_and_preserves_all_ten_screening_tasks(self):
        parents = {i: read(PRIOR/'parents'/f'{i}.json') for i in range(13)}
        cases = make_cases(parents)
        by_split = {s: [c for c in cases if c['split'] == s] for s in ('development', 'calibration', 'screening')}
        self.assertEqual([len(v) for v in by_split.values()], [9, 6, 66])
        seed_sets = [{c['seed'] for c in v} for v in by_split.values()]
        self.assertTrue(all(not a & b for i, a in enumerate(seed_sets) for b in seed_sets[i+1:]))
        self.assertEqual(len({parents[c['program']]['task'] for c in by_split['screening']}), 10)
        self.assertEqual(sum(c['condition_group'] == 'clean' for c in by_split['screening']), 30)
        self.assertFalse({c['program'] for c in by_split['development']} & {c['program'] for c in by_split['screening']})

    def test_failed_generated_body_does_not_silently_shrink_joint_library(self):
        objects = input_objects()
        records = {b['id']: {'status': 'fitted', 'model': {'body': b['id']}} for b in objects['bodies']}
        records['generated_1'] = {'status': 'incomplete_training', 'model': None}
        specs, dispositions = learned_specs(objects, records)
        self.assertEqual(len(specs['fixed_library_learned']['entries']), 2)
        self.assertEqual(specs['joint_learned'], {'kind': 'baseline', 'name': 'actions_simple'})
        self.assertEqual(dispositions['joint_learned']['missing_bodies'], ['generated_1'])

    def test_calibration_cannot_select_invalid_candidate_or_discard_bad_learned_portfolio(self):
        objects = input_objects()
        records = {b['id']: {'status': 'fitted', 'model': {'body': b['id']}} for b in objects['bodies']}
        calibration = {'original': {'a': row(False), 'b': row(False)}}
        calibration.update({name: {'a': row(False), 'b': row(False)} for name in fixed_specs(objects)})
        calibration['generated_0__always'] = {'a': row(True, 1, False), 'b': row(True, 1)}
        calibration['generated_1__simple'] = {'a': row(True, 20), 'b': row(True, 20)}
        calibration['joint_learned'] = {'a': row(False, 50), 'b': row(False, 50)}
        calibration['fixed_library_learned'] = copy.deepcopy(calibration['joint_learned'])
        plan = select_screen(objects, records, calibration)
        self.assertEqual(plan['fixed_selection'], 'generated_1__simple')
        self.assertEqual(plan['plans']['joint_learned']['kind'], 'portfolio')
        self.assertEqual(len(plan['plans']['joint_learned']['entries']), 4)
        calibration['original']['a']['valid'] = False
        plan = select_screen(objects, records, calibration)
        self.assertIsNone(plan['fixed_selection'])
        self.assertEqual(plan['plans']['generated_fixed'], {'kind': 'baseline', 'name': 'actions_simple'})

    def test_native_trigger_parity_detects_mismatch(self):
        models = entries()
        checkpoint = {'index': 1, 'features': sample(0, 'heldout', .1, 0)['features']}
        event = {'fired': True, 'steps': 1}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root/'episode/native_runtime/messages.json'
            def messages():
                return [{'role': 'tool', 'content': json.dumps({'stdout':
                    'EVOLUTION_CHECKPOINT '+json.dumps(checkpoint)+'\nEVOLUTION_INTERVENTION '+json.dumps(event)})}]
            write_new(path, messages())
            rows = {'case': {'valid': True, 'result_path': 'episode/result.json'}}
            result = portfolio_events(root, rows, {'kind': 'portfolio', 'entries': models})
            self.assertEqual(result['events'][0]['selected_body'], 'left')
            event['fired'] = False
            path.write_text(json.dumps(messages()), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'compiled learned trigger disagrees'):
                portfolio_events(root, rows, {'kind': 'portfolio', 'entries': models})


if __name__ == '__main__':
    unittest.main()
