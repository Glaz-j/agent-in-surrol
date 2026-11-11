"""Analysis must retain failures and reject incomplete paired experiments."""
import unittest
from scripts.compare_deployment_development import ARMS, expected_cases, summarize


class ComparisonTest(unittest.TestCase):
    def rows(self):
        return [{"source": 0, "task": "NeedlePick", "seed": seed, "condition": "clean", "policy": arm,
                 "valid_success": not (seed == 1 and arm == "p0" or seed == 2 and arm == "fusion"),
                 "env_steps": 20 + seed, "path_m_total": .1, "public_state_queries": 2,
                 "local_retries": 0, "model_calls": 0, "total_tokens": 0}
                for seed in (1, 2, 3) for arm in ARMS]

    def test_gains_and_regressions_both_retained(self):
        d = summarize(self.rows())
        p = next(p for p in d["pairs"] if (p["left"], p["right"]) == ("p0", "fusion"))
        self.assertEqual((p["n"], p["common_success_n"]), (3, 1))
        self.assertEqual([x[2] for x in p["right_gains"]], [1])
        self.assertEqual([x[2] for x in p["right_regressions"]], [2])
        self.assertEqual(p["common_success_costs"]["fusion"]["env_steps"], 23)
        self.assertEqual(d["arms"][0]["n"], 3)

    def test_incomplete_or_duplicate_pairs_rejected(self):
        for rows in (self.rows()[:-1], self.rows() + self.rows()[:1]):
            with self.assertRaises(ValueError):
                summarize(rows)

    def test_declared_coverage(self):
        cases = expected_cases()
        self.assertEqual(len(cases), 240)
        self.assertEqual(sum(c[3] == "clean" for c in cases), 150)
        self.assertEqual({c[0] for c in cases if c[3] != "clean"}, {1, 2})


if __name__ == "__main__":
    unittest.main()
