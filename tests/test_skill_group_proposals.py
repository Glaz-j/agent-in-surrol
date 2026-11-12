import copy
import unittest
from unittest.mock import patch

from repro.skill_group_learning.proposal import validate_population
from tests.test_skill_groups import version, rule


def population():
    a = version()
    b = copy.deepcopy(a)
    b['id'] = 'bounded_moves'
    b['body'] = "values = dict(args)\nvalues['max_steps'] = min(args['max_steps'], 5)\nreturn original(values)"
    return {'candidates': [{'id': 'atomic', 'parents': [], 'rationale': 'isolate variants', 'structure': rule(1), 'versions': [a, b]},
                           {'id': 'merged', 'parents': [], 'rationale': 'share evidence', 'structure': rule(8), 'versions': [copy.deepcopy(a), copy.deepcopy(b)]}]}


class GroupProposalTests(unittest.TestCase):
    def test_every_retained_version_is_compiled_under_its_actual_policy(self):
        value = population()
        with patch('repro.skill_group_learning.proposal.compile_groups') as compile_:
            validate_population(value, {'p0': {'task': 'NeedlePick'}})
        self.assertEqual(compile_.call_count, 4)
        self.assertEqual({c.args[-1]['version'] for c in compile_.call_args_list}, {'counted_moves', 'bounded_moves'})

    def test_old_version_cannot_silently_change_or_claim_unknown_ancestry(self):
        v = version()
        value = population()
        value['candidates'][0]['versions'][0]['body'] = 'return original(args)'
        with self.assertRaisesRegex(ValueError, 'changed in place'):
            validate_population(value, {'p0': {'task': 'NeedlePick'}}, known_versions={v['id']: v})
        value = population()
        value['candidates'][0]['versions'][0]['parents'] = ['unknown']
        with self.assertRaisesRegex(ValueError, 'unknown version parent'):
            validate_population(value, {'p0': {'task': 'NeedlePick'}})

    def test_renaming_does_not_create_new_executable_candidate(self):
        value = population()
        value['candidates'][1]['structure'] = rule(1)
        with patch('repro.skill_group_learning.proposal.compile_groups'):
            with self.assertRaisesRegex(ValueError, 'identical joint candidate'):
                validate_population(value, {'p0': {'task': 'NeedlePick'}})

    def test_hash_lookup_is_rejected_as_a_version_feature(self):
        value = population()
        value['candidates'][0]['versions'][0]['applicability'] = "group.get('key') == 'memorized'"
        with self.assertRaisesRegex(ValueError, 'hashes'):
            validate_population(value, {'p0': {'task': 'NeedlePick'}})


if __name__ == '__main__': unittest.main()
