import copy
import unittest

from repro.recovery_refinement.gate import decide


def rows(successes, steps=30, queries=8):
    return {str(i): {'valid': True, 'result': {'success': success, 'env_steps': steps,
                                            'public_state_queries': queries}}
            for i, success in enumerate(successes)}


def event(case, chosen='new', steps=2, matches=True):
    return {'case': str(case), 'chosen': chosen, 'steps': steps, 'matches': matches}


class RefinementGateTests(unittest.TestCase):
    def test_complete_gain_requires_new_body_execution_on_the_gained_case(self):
        ref = {'simple': rows([True, False]), 'fixed_library': rows([True, False])}
        candidate = rows([True, True])
        for events in ([], [event(0)], [event(1, steps=0)], [event(1, chosen='fixed')]):
            self.assertFalse(decide(candidate, ref, events, ['new'], training_valid=True)['eligible'])
        self.assertTrue(decide(candidate, ref, [event(1)], ['new'], training_valid=True)['eligible'])

    def test_gain_over_weak_selector_or_regression_does_not_expand(self):
        ref = {'simple': rows([True, True]), 'fixed_library': rows([True, False])}
        self.assertFalse(decide(rows([True, True]), ref, [event(1)], ['new'], training_valid=True)['eligible'])
        ref = {'simple': rows([True, False]), 'fixed_library': rows([False, False])}
        result = decide(rows([False, True]), ref, [event(1)], ['new'], training_valid=True)
        self.assertFalse(result['eligible'])
        self.assertEqual(result['regressions_against_reference_union'], ['0'])

    def test_cost_gain_needs_equal_outcomes_queries_and_real_new_body_use(self):
        ref = {'simple': rows([True, True], 40), 'fixed_library': rows([True, True], 30)}
        self.assertTrue(decide(rows([True, True], 27), ref, [event(0)], ['new'], training_valid=True)['eligible'])
        for candidate, events in ((rows([True, True], 28), [event(0)]),
                                  (rows([True, False], 10), [event(0)]),
                                  (rows([True, True], 20, 9), [event(0)]),
                                  (rows([True, True], 20), [])):
            self.assertFalse(decide(candidate, ref, events, ['new'], training_valid=True)['eligible'])

    def test_invalid_missing_or_mismatched_evidence_is_not_success(self):
        ref = {'simple': rows([True, False]), 'fixed_library': rows([True, False])}
        candidate = rows([True, True])
        for training, events in ((False, [event(1)]), (True, [event(1, matches=False)])):
            self.assertFalse(decide(candidate, ref, events, ['new'], training_valid=training)['eligible'])
        broken = copy.deepcopy(candidate)
        broken['0']['valid'] = False
        self.assertFalse(decide(broken, ref, [event(1)], ['new'], training_valid=True)['eligible'])
        with self.assertRaisesRegex(ValueError, 'coverage'):
            decide({'0': candidate['0']}, ref, [], ['new'], training_valid=True)


if __name__ == '__main__':
    unittest.main()
