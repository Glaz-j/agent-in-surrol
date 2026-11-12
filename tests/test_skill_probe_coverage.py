import ast
import unittest

from repro.skill_probe_coverage.selection import truth, feasibility, probe_plan


def point(index, methods, grip=False):
    return {'index': index, 'features': [0., .5],
            'group': {'scope': 'psm', 'methods': methods, 'has_grip': grip}}


class CoverageTests(unittest.TestCase):
    def test_unknown_arguments_do_not_exclude_possible_body(self):
        version = {'scope': 'psm', 'applicability': "method == 'move_to' and args.get('gripper', 1) < 0"}
        self.assertTrue(feasibility(point(1, ['move_to']), version)['possible'])
        self.assertFalse(feasibility(point(0, ['move_to_both']), version)['possible'])

    def test_group_guard_excludes_gripper_only_tail(self):
        version = {'scope': 'psm', 'applicability': "'move_to' in group['methods'] and group['has_grip'] and method in ('move_to', 'set_gripper')"}
        self.assertFalse(feasibility(point(6, ['set_gripper'], True), version)['possible'])
        self.assertTrue(feasibility(point(1, ['move_to', 'set_gripper'], True), version)['possible'])

    def test_unknowns_boolean_values_and_short_circuit(self):
        for expression, expected in [
            ('False and args.get("x")', False), ('True or memory.get("x")', True),
            ('not args.get("x")', None), ('features[0] > 0', None),
            ('(args.get("x") or "move_to") == "move_to"', None),
            ('("move_to" or "x") == "move_to"', True),
            ('0 < args.get("x") < -1', None),
            ('1 > 2 < args.get("x")', False),
            ('group.get("missing") == 1', False),
            ('len(group["methods"]) == 1', True),
            ('args.get("x") + 2 > 0', None),
        ]:
            with self.subTest(expression=expression):
                self.assertIs(truth(ast.parse(expression, mode='eval').body, {'group': {'methods': ['move_to']}}), expected)

    def test_version_specific_coverage_preserves_cap_and_no_duplicates(self):
        case = {'id': 'scene'}
        candidate = {'versions': [
            {'id': 'move', 'scope': 'psm', 'applicability': "method == 'move_to'"},
            {'id': 'grip', 'scope': 'psm', 'applicability': "method == 'set_gripper'"}]}
        observations = {'scene': {'entry': [point(0, ['move_to_both']), point(1, ['move_to']),
            point(2, ['set_gripper']), point(4, ['move_to']), point(6, ['set_gripper'])]}}
        plan = probe_plan([case], candidate, observations, 2)
        self.assertEqual([p['index'] for p in plan['selected']['scene']['move']], [1, 4])
        self.assertEqual([p['index'] for p in plan['selected']['scene']['grip']], [2, 6])
        self.assertEqual(len(plan['jobs']), 4)

    def test_unknown_state_only_guard_and_no_eligible_groups(self):
        version = {'id': 'v', 'scope': 'ecm', 'applicability': "memory.get('ready', False)"}
        p = point(0, ['move_to']); p['group']['scope'] = 'ecm'
        self.assertTrue(feasibility(p, version)['possible'])
        p['features'][1] = .01
        plan = probe_plan([{'id': 'scene'}], {'versions': [version]}, {'scene': {'entry': [p]}}, 2)
        self.assertEqual(plan['jobs'], [])


if __name__ == '__main__': unittest.main()
