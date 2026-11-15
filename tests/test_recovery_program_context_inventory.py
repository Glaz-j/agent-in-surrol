import json
import unittest

from scripts.inspect_recovery_program_context import inventory


def cells(*code):
    return [{'tool_calls': [{'function': {'name': 'python', 'arguments': json.dumps({'code': c})}}]}
            for c in code]


class ProgramContextInventoryTests(unittest.TestCase):
    def test_derived_target_keeps_original_observation_despite_unassigned_refresh(self):
        result = inventory(cells('s = robo.state(); g = np.array(s.grasp_point)',
                                 'robo.move_to(g, 1); print(robo.state()); robo.move_to(g, -1)'))
        first, second = result['action_dependencies']
        self.assertEqual(first['observation_dependencies'], [
            {'observation_statement': 0, 'intervening_action_statements': []}])
        self.assertEqual(second['observation_dependencies'], [
            {'observation_statement': 0, 'intervening_action_statements': [2]}])

    def test_rebinding_target_changes_the_observation_dependency(self):
        result = inventory(cells('s = robo.state(); g = np.array(s.grasp_point); robo.move_to(g, 1)',
                                 's = robo.state(); g = np.array(s.grasp_point); robo.move_to(g, -1)'))
        self.assertEqual(result['action_dependencies'][1]['observation_dependencies'], [
            {'observation_statement': 3, 'intervening_action_statements': []}])

    def test_compound_source_is_explicitly_uncertain_and_never_executed(self):
        result = inventory(cells('s = robo.state()',
                                 'if s.holding:\n    robo.move_to(s.place_point, -1)'))
        self.assertTrue(result['action_dependencies'][0]['opaque_or_compound_in_slice'])
        self.assertEqual(result['action_statements'], 1)


if __name__ == '__main__':
    unittest.main()
