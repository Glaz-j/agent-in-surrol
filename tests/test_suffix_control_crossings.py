import unittest
from scripts.analyze_suffix_control_crossings import choice_headroom


ARMS = ('a', 'b', 'c')


def matrix(patterns):
    return [{'arm': arm, 'variant': variant, 'supported': True, 'qualified': True,
             'qualified_success': patterns[arm][i], 'steps': 20, 'queries': 5}
            for arm in ARMS for i, variant in enumerate(('snapshot', 'inline'))]


class ControllerChoiceTests(unittest.TestCase):
    def test_crossing_between_weak_arms_is_not_headroom_above_shared_winner(self):
        result = choice_headroom(matrix({'a': (True, False), 'b': (False, True), 'c': (True, True)}), ARMS)
        self.assertEqual(len(result['completion_crossings']), 1)
        self.assertEqual(result['shared_successful_controllers'], ['c'])
        self.assertEqual(result['oracle_extra_completions'], 0)

    def test_disjoint_winners_have_one_hindsight_completion_of_headroom(self):
        result = choice_headroom(matrix({'a': (True, False), 'b': (False, True), 'c': (False, False)}), ARMS)
        self.assertEqual(result['oracle_extra_completions'], 1)
        self.assertEqual(result['hindsight_oracle_completions'], 2)

    def test_fast_failures_and_unreachable_variant_do_not_create_cost_evidence(self):
        rows = matrix({'a': (True, False), 'b': (False, False), 'c': (False, False)})
        for row in rows:
            if not row['qualified_success']:
                row.update(steps=1, queries=0)
        result = choice_headroom(rows, ARMS)
        self.assertEqual(result['oracle_extra_completions'], 0)
        self.assertEqual(result['cost_crossings'], [])
        self.assertEqual(result['success_only_cost_frontiers']['inline'], [])

    def test_cost_crossing_requires_pareto_dominance_on_successes(self):
        rows = matrix({'a': (True, True), 'b': (True, True), 'c': (False, False)})
        rows[0].update(steps=10)
        rows[3].update(steps=10)
        self.assertEqual(len(choice_headroom(rows, ARMS)['cost_crossings']), 1)
        rows[0].update(queries=6)  # Trade-off, not dominance.
        self.assertEqual(choice_headroom(rows, ARMS)['cost_crossings'], [])

    def test_missing_duplicate_invalid_and_unknown_cost_are_not_silent_exclusions(self):
        rows = matrix({'a': (True, True), 'b': (False, True), 'c': (False, False)})
        with self.assertRaises(ValueError): choice_headroom(rows[:-1], ARMS)
        with self.assertRaises(ValueError): choice_headroom(rows+[rows[0]], ARMS)
        rows[0]['qualified'] = False
        self.assertFalse(choice_headroom(rows, ARMS)['comparison_valid'])
        self.assertIsNone(choice_headroom(rows, ARMS)['oracle_extra_completions'])
        rows[0]['qualified'] = True; rows[0]['steps'] = None
        with self.assertRaises(ValueError): choice_headroom(rows, ARMS)


if __name__ == '__main__': unittest.main()
