"""Counterexamples for observed mechanism use, not trial-controller tests."""
import unittest

from scripts.analyze_agent_evaluation import mechanism_activity


def row(roles, think=None):
    return {"requests":sum(roles.values()),"roles":roles,"explicit_think_actions":think}


class ActivityTests(unittest.TestCase):
    def test_unknown_planning_is_not_zero_and_failures_are_not_filtered(self):
        rows = [row({"online":3}, 0), row({"online":5}, 2), row({}, None)]
        rows[0]["native_success"], rows[1]["native_success"] = False, True
        value = mechanism_activity(rows,"react")
        self.assertEqual(value["request_roles"],{"online":8})
        self.assertEqual(value["explicit_think"],{
            "applicable":True,"known_sum":2,"observed_episodes":2,"unknown_episodes":1,
            "zero_action_episodes":1,"positive_action_episodes":1})

    def test_multiple_helpers_and_inapplicable_planning_are_distinct(self):
        value = mechanism_activity([row({"policy_generation":1,"helper_generation":2}),
                                    row({"policy_generation":1})],"cap")
        self.assertEqual(value["helper_generation_requests"],2)
        self.assertEqual(value["episodes_using_helper_generation"],1)
        self.assertIsNone(value["explicit_think"]["known_sum"])
        self.assertEqual(value["explicit_think"]["unknown_episodes"],0)
        self.assertFalse(value["explicit_think"]["applicable"])

    def test_inconsistent_accounting_and_invalid_counts_are_rejected(self):
        bad = row({"online":1});bad["requests"]=2
        with self.assertRaisesRegex(ValueError,"accounting"):
            mechanism_activity([bad],"react")
        for count in (-1,True,1.5):
            with self.assertRaisesRegex(ValueError,"explicit-think"):
                mechanism_activity([row({"online":1},count)],"react")
        with self.assertRaisesRegex(ValueError,"another interface"):
            mechanism_activity([row({"online":1},1)],"direct")


if __name__ == '__main__':
    unittest.main()
