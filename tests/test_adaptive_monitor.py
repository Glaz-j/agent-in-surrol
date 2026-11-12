import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from repro.adaptive_monitor.proposal import validate_population
from repro.adaptive_monitor.feedback import counterexamples
from repro.program_learning.artifacts import write_new, sha


def fixture():
    pair = {'id': 'one', 'rationale': 'fixture', 'policy_rules': [], 'monitor_expression': 'False',
            'repair_body': 'return result', 'failure_boundary': 'fixture only'}
    left = {'pair': pair, 'layout': {'priority_expression': 'move and next_grip', 'max_new_boundaries': 3}}
    right = copy.deepcopy(left)
    right['pair']['id'] = 'two'
    right['layout']['priority_expression'] = 'grip and next_move'
    return {'candidates': [left, right]}


class JointProposalTests(unittest.TestCase):
    def test_same_behavior_distinct_layout_is_a_valid_joint_comparison(self):
        value = fixture()
        self.assertEqual(validate_population(value), value)

    def test_renaming_without_executable_change_is_rejected(self):
        value = fixture()
        value['candidates'][1]['layout'] = copy.deepcopy(value['candidates'][0]['layout'])
        with self.assertRaises(ValueError): validate_population(value)

    def test_layout_cannot_dispatch_on_seed_or_invoke_robot(self):
        for expression in ('seed == 1280', 'robo.state()', 'next_move / 0'):
            value = fixture()
            value['candidates'][0]['layout']['priority_expression'] = expression
            with self.assertRaises(ValueError): validate_population(value)

    def test_feedback_excludes_host_identity_and_rejects_confirmation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_new(root/'manifest.json', {'development_seed': 1280})
            episode = root/'search/hidden_case/monitored'
            write_new(episode/'native_runtime/messages.json', [
                {'role': 'system', 'content': 'PRIVATE_SYSTEM_CONTEXT'},
                {'role': 'tool', 'content': json.dumps({'stdout': 'public_position'})}])
            write_new(episode/'public_trace.json', {'before': 'PRIVATE_PHYSICS_STATE'})
            record = {'candidate': 'PRIVATE_SCENARIO_ID', 'seed': 1280, 'monitor_events': [],
                      'evidence': {'valid': True, 'score': 2., 'cost': 100},
                      'rows': {'monitored': {'valid': True, 'result': {'success': False, 'env_steps': 50,
                        'public_state_queries': 3, 'task': 'PRIVATE_TASK_ID'},
                        'result_path': 'search/hidden_case/monitored/result.json'}}}
            path = root/'search/hidden_case/pair.json'
            write_new(path, record)
            history = [{'candidate': record['candidate'], **record['evidence'],
                        'pair_path': 'search/hidden_case/pair.json', 'pair_sha256': sha(path)}]
            view = counterexamples(root, history)
            self.assertIn('public_position', json.dumps(view))
            for hidden in ('PRIVATE_', 'hidden_case', '1280'):
                self.assertNotIn(hidden, json.dumps(view))
            held = root/'confirmation/pair.json'
            write_new(held, record)
            history[0].update(pair_path='confirmation/pair.json', pair_sha256=sha(held))
            with self.assertRaises(ValueError): counterexamples(root, history)


if __name__ == '__main__': unittest.main()
