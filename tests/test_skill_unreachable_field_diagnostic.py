import ast
import unittest

from scripts.diagnose_skill_group_unreachable_fields import counterfactual


class UnreachableFieldDiagnosticTests(unittest.TestCase):
    def test_direct_return_preserves_value_and_query_order(self):
        text = 'def hs_version_0_move_to(result, events):\n    events.append("before")\n    return result\n    events.append(result.jaws_blocked)'
        changed, sites = counterfactual(text)
        self.assertEqual(len(sites), 1)
        for source in (text, changed):
            namespace = {}
            exec(source, namespace)
            events = []
            result = object()
            self.assertIs(namespace['hs_version_0_move_to'](result, events), result)
            self.assertEqual(events, ['before'])

    def test_unreachable_assignment_still_makes_name_local(self):
        text = 'def hs_version_0_move_to(result):\n    return local\n    local = result.jaws_blocked'
        changed, sites = counterfactual(text)
        self.assertEqual(len(sites), 1)
        for source in (text, changed):
            namespace = {'local': 7}
            exec(source, namespace)
            with self.assertRaises(UnboundLocalError):
                namespace['hs_version_0_move_to'](object())

    def test_conditional_return_does_not_hide_reachable_bad_field(self):
        text = 'def hs_version_0_move_to(result, flag):\n    if flag:\n        return result\n    return result.jaws_blocked'
        changed, sites = counterfactual(text)
        self.assertEqual(sites, [])
        namespace = {}
        exec(changed, namespace)
        with self.assertRaises(AttributeError):
            namespace['hs_version_0_move_to'](object(), False)

    def test_nested_return_does_not_hide_outer_reachable_read(self):
        text = 'def hs_version_0_move_to(result):\n    def helper():\n        return 1\n    return result.jaws_blocked'
        changed, sites = counterfactual(text)
        self.assertEqual(sites, [])
        self.assertEqual(ast.dump(ast.parse(text)), ast.dump(ast.parse(changed)))

    def test_gripper_and_other_fields_are_unchanged(self):
        text = 'def hs_version_0_set_gripper(result):\n    return result\n    x = result.jaws_blocked\ndef hs_version_0_move_to(result):\n    return result\n    x = result.reached'
        changed, sites = counterfactual(text)
        self.assertEqual(sites, [])
        self.assertEqual(ast.dump(ast.parse(text)), ast.dump(ast.parse(changed)))


if __name__ == '__main__':
    unittest.main()
