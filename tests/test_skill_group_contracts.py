import copy
import unittest

from repro.skill_group_contracts.proposal import proposal_contract, validate_required_structure, validate_candidate_prefix
from repro.skill_group_learning_v3.proposal import TOOL


class ProposalContractTests(unittest.TestCase):
    def test_fixed_and_atomic_schema_admit_only_the_required_structure(self):
        for width in (1, 4):
            required = {'cut_expression': '0', 'max_statements': width, 'interface_mode': 'sequence'}
            system, tool = proposal_contract(required)
            properties = tool['function']['parameters']['properties']['candidates']['items']['properties']['structure']['properties']
            self.assertEqual({key: spec['enum'][0] for key, spec in properties.items()}, required)
            self.assertTrue(all(len(spec['enum']) == 1 for spec in properties.values()))
            self.assertIn('BOTH candidates must use EXACTLY', system)
            self.assertNotIn('Two different group structures', tool['function']['description'])

    def test_open_structure_search_retains_all_three_structure_dimensions(self):
        system, tool = proposal_contract()
        candidate = tool['function']['parameters']['properties']['candidates']['items']['properties']
        self.assertEqual(candidate['structure'], TOOL['function']['parameters']['properties']['candidates']['items']['properties']['structure'])
        self.assertIn('Structure is a search variable', system)

    def test_contract_creation_does_not_mutate_frozen_tool_or_input(self):
        old = copy.deepcopy(TOOL)
        required = {'cut_expression': '0', 'max_statements': 4, 'interface_mode': 'sequence'}
        original = copy.deepcopy(required)
        _, tool = proposal_contract(required)
        tool['function']['parameters']['properties']['candidates']['items']['properties']['structure']['properties']['cut_expression']['enum'][0] = '1'
        self.assertEqual(TOOL, old)
        self.assertEqual(required, original)

    def test_local_validation_rejects_instead_of_rewriting_wrong_structure(self):
        required = {'cut_expression': '0', 'max_statements': 4, 'interface_mode': 'sequence'}
        value = {'candidates': [{'structure': copy.deepcopy(required)}, {'structure': {**required, 'max_statements': 8}}]}
        before = copy.deepcopy(value)
        with self.assertRaisesRegex(ValueError, 'changed its structure'):
            validate_required_structure(value, required)
        self.assertEqual(value, before)
        value['candidates'][1]['structure'] = copy.deepcopy(required)
        self.assertIs(validate_required_structure(value, required), value)

    def test_request_namespaces_exclude_historical_stage_ids_without_renaming(self):
        value = {'candidates': [{'id': 'o0_joint_s0_first'}, {'id': 'o0_joint_s0_second'}]}
        before = copy.deepcopy(value)
        with self.assertRaisesRegex(ValueError, 'outside this request namespace'):
            validate_candidate_prefix(value, 'o0_joint_s1_')
        self.assertEqual(value, before)
        self.assertIs(validate_candidate_prefix(value, 'o0_joint_s0_'), value)
        system, tool = proposal_contract(candidate_prefix='o0_joint_s1_')
        pattern = tool['function']['parameters']['properties']['candidates']['items']['properties']['id']['pattern']
        self.assertRegex('o0_joint_s1_first', pattern)
        self.assertNotRegex('o0_joint_s0_first', pattern)
        self.assertNotRegex('o0_joint_s1_'+'x'*40, pattern)
        self.assertIn('never a runtime feature', system)


if __name__ == '__main__': unittest.main()
