import ast
import json
import unittest

from repro.program_learning.analysis import Alpha
from repro.program_learning.artifacts import ROOT, read
from repro.recovery_suffix_context.dependencies import extract


def parent(code):
    return {'responses': [{'tool_calls': [{'function': {'name': 'python', 'arguments': json.dumps({'code': code})}}]}]}


class ContinuationDependencyTests(unittest.TestCase):
    def inspect(self, suffix, prefix='p = [0, 0, 0]\nz = 0\n', roots=None):
        return extract(parent(prefix+suffix), start_statement=len(ast.parse(prefix).body), roots=roots or ['p', 'z'])

    def test_transitive_copy_and_read_before_rebinding(self):
        record = self.inspect('q = p.copy()\np = [1, 1, 1]\nz = z + 1\nrobo.move_to([q[0], q[1], z], -1)')
        self.assertTrue(record['features']['complete_suffix'])
        event = record['features']['events'][0]
        self.assertEqual(event['argument_binding_dependencies'], {'xyz_x': [0], 'xyz_y': [0], 'xyz_z': [1], 'gripper': []})

    def test_overwrite_and_new_observation_remove_old_explicit_dependency(self):
        record = self.inspect('s = robo.state()\np = s.grasp_point\nz = 2\nrobo.move_to([p[0], p[1], z], 1)')
        self.assertTrue(record['features']['complete_suffix'])
        self.assertTrue(all(not v for v in record['features']['events'][-1]['argument_binding_dependencies'].values()))

    def test_partial_unknown_is_not_silently_treated_as_empty_suffix(self):
        for suffix, reason in [('if z > 0:\n    robo.move_to(p, -1)', 'compound_or_unsupported_statement'),
                               ('helper(p)\nrobo.move_to(p, -1)', 'unknown_helper_call'),
                               ('q = p\nq[0] = z\nrobo.move_to(p, -1)', 'mutation_or_destructuring')]:
            with self.subTest(suffix=suffix):
                features = self.inspect(suffix)['features']
                self.assertFalse(features['complete_suffix'])
                self.assertEqual(features['unknown_reason'], reason)

    def test_renaming_and_unrelated_assignments_do_not_change_features(self):
        code = 'p = [0, 0, 0]\nz = 0\nq = p.copy()\nrobo.move_to([q[0], q[1], z], -1)'
        reference = extract(parent(code), start_statement=2, roots=['p', 'z'])['features']
        renamed = ast.unparse(Alpha({'p': 'item', 'z': 'height', 'q': 'temporary'}).visit(ast.parse(code)))
        actual = extract(parent(renamed), start_statement=2, roots=['item', 'height'])['features']
        self.assertEqual(reference, actual)
        self.assertEqual(reference, self.inspect('unused = 9876\nq = p.copy()\nrobo.move_to([q[0], q[1], z], -1)')['features'])

    def test_future_use_changes_even_with_identical_prefix(self):
        keep_anchor = self.inspect('robo.move_to([p[0], p[1], z], -1)')['features']
        live_height = self.inspect('robo.move_to([p[0], p[1], p[2]], -1)')['features']
        self.assertNotEqual(keep_anchor, live_height)
        # This checks representation distinguishability, not physical benefit.
        self.assertEqual(keep_anchor['events'][0]['argument_binding_dependencies']['xyz_z'], [1])
        self.assertEqual(live_height['events'][0]['argument_binding_dependencies']['xyz_z'], [0])

    def test_unknown_binding_and_dynamic_calls_are_rejected(self):
        with self.assertRaises(ValueError):
            extract(parent('p = 0\nrobo.move_to(p, -1)'), start_statement=1, roots=['absent'])
        self.assertFalse(self.inspect('robo.move_to(*p)')['features']['complete_suffix'])
        with self.assertRaisesRegex(ValueError, 'shadows'):
            self.inspect('robo.move_to(p, -1)', prefix='np = 2\np = [0, 0, 0]\nz = 0\n')

    def test_nested_native_queries_and_printed_actions_keep_evaluation_order(self):
        features = self.inspect('q = np.array(robo.state(0).grasp_point)\nprint(robo.move_to(q.tolist(), -1), robo.set_gripper(False))')['features']
        self.assertTrue(features['complete_suffix'])
        self.assertEqual([e['method'] for e in features['events']], ['state', 'move_to', 'set_gripper'])
        self.assertEqual(features['events'][-1]['jaw_command_signs'], {'close': 'open'})
        self.assertEqual(features['events'][1]['argument_binding_dependencies']['xyz'], [])

    def test_arm_and_step_cap_do_not_disappear_when_literal_arguments_have_no_dependencies(self):
        events = self.inspect('robo.set_gripper(arm=1, steps=3)\nrobo.move_to(p, -1, arm=0, max_steps=7)')['features']['events']
        self.assertEqual(events[0]['jaw_command_signs'], {'close': 'close'})
        self.assertEqual(events[0]['arm_selector'], {'kind': 'literal', 'value': 1})
        self.assertEqual(events[1]['arm_selector'], {'kind': 'literal', 'value': 0})
        self.assertEqual([e['declared_step_cap'] for e in events], [3, 7])

    def test_all_supported_real_source_boundaries_are_alpha_invariant(self):
        from repro.program_learning.analysis import python_cells, names
        corpus = ROOT/'runs/recovery-fresh-source-replay-v1-20261116'
        if not (corpus/'manifest.json').exists():
            self.skipTest('published native source fixture unavailable')
        import copy
        for case in read(corpus/'manifest.json')['cases']:
            original = read(corpus/'parents'/f"{case['program']}.json")
            app = read(ROOT/'runs/recovery-fresh-source-screen-v1-20261116/prepared/none'/f"{case['program']}.json")
            if 'program' not in app:
                continue
            bindings = set().union(*(names(ast.parse(c['code']), ast.Store) for c in python_cells(original['responses'])))
            mapping = {name: 'renamed_'+str(i) for i, name in enumerate(sorted(bindings))}
            changed = copy.deepcopy(original)
            for cell in python_cells(changed['responses']):
                code = ast.unparse(Alpha(mapping).visit(ast.parse(cell['code'])))
                changed['responses'][cell['response_index']]['tool_calls'][cell['tool_index']]['function']['arguments'] = json.dumps({'code': code})
            for block in app['binding_policy']['blocks']:
                roots = block['context']['private_roots']; start = block['statement']+1
                with self.subTest(source=case['id'], start=start):
                    expected = extract(original, start_statement=start, roots=roots)['features']
                    actual = extract(changed, start_statement=start, roots=[mapping[n] for n in roots])['features']
                    self.assertEqual(expected, actual)


if __name__ == '__main__':
    unittest.main()
