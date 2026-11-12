import unittest
from scripts.audit_skill_group_continual_v4_snapshot import expected_contract
from repro.skill_group_reachable.continual import ORDERS, BRANCHES, FIXED_STRUCTURE
from repro.skill_group_contracts.proposal import proposal_contract


class ContractAuditTests(unittest.TestCase):
    def setUp(self):
        self.m = {'orders': ORDERS, 'branches': BRANCHES}

    def test_expected_request_is_bound_to_order_branch_and_stage(self):
        value = expected_contract('search/order2/fixed/stage1/proposal', {'branch': 'fixed', 'stage': 1}, self.m)
        order, branch, stage, namespace, system, tool = value
        self.assertEqual((order, branch, stage, namespace), (2, 'fixed', 1, 'o2_fixed_s1_'))
        self.assertEqual((system, tool), proposal_contract(FIXED_STRUCTURE, candidate_prefix=namespace))
        other = expected_contract('search/order1/fixed/stage1/proposal', {'branch': 'fixed', 'stage': 1}, self.m)
        self.assertNotEqual(tool, other[-1])

    def test_future_stage_other_branch_and_path_aliases_are_rejected(self):
        for path, view in [
            ('search/order3/fixed/stage0/proposal', {'branch': 'fixed', 'stage': 0}),
            ('search/order0/fixed/stage3/proposal', {'branch': 'fixed', 'stage': 3}),
            ('search/order0/fixed/stage1/proposal', {'branch': 'joint', 'stage': 1}),
            ('search/order0/fixed/stage1/proposal', {'branch': 'fixed', 'stage': 0}),
            ('search/order00/fixed/stage1/proposal', {'branch': 'fixed', 'stage': 1}),
            ('search/order0/A/stage1/proposal', {'branch': 'A', 'stage': 1})]:
            with self.subTest(path=path, view=view), self.assertRaises(ValueError):
                expected_contract(path, view, self.m)

    def test_joint_and_single_keep_structure_search_open(self):
        for branch in ('joint', 'single'):
            *_, tool = expected_contract(f'search/order0/{branch}/stage0/proposal', {'branch': branch, 'stage': 0}, self.m)
            properties = tool['function']['parameters']['properties']['candidates']['items']['properties']['structure']['properties']
            self.assertNotIn('enum', properties['max_statements'])
            self.assertEqual(properties['max_statements']['maximum'], 8)


if __name__ == '__main__': unittest.main()
