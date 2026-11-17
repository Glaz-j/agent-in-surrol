"""Analytical counterexamples for the registered evaluation statistics."""
import copy
import json
from pathlib import Path
import unittest

from scripts.analyze_agent_evaluation import (analyze, contrasts, exact_mcnemar, holm,
    metric, paired_comparisons, repetitions, stratified_difference, wilson)

ROOT = Path(__file__).resolve().parents[1]


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((ROOT / "results/agent-evaluation-formal-v1-20261117/aggregate.json").read_bytes())
        cls.row = cls.report["rows"][0]

    def test_exact_test_and_prespecified_families(self):
        self.assertEqual(exact_mcnemar(0, 0), 1)
        self.assertEqual(exact_mcnemar(6, 0), .03125)
        self.assertEqual(exact_mcnemar(2, 2), 1)
        self.assertEqual(holm([.03, .01, .04]), [.06, .03, .06])
        entries = list(contrasts())
        self.assertEqual([sum(x[0] == f for x in entries) for f in ("framework", "effort", "robustness")], [12, 5, 10])

    def test_unknown_usage_is_not_zero_or_known_subtotal(self):
        row = copy.deepcopy(self.row)
        row["usage"]["input_tokens"] = {"known_sum": 100, "unknown_records": 1}
        self.assertIsNone(metric(row, "input_tokens"))
        self.assertIsNone(metric(row, "uncached_input_tokens"))
        row["native_success"] = False
        self.assertIsNone(metric(row, "physical_success_time_s"))
        self.assertGreater(metric(row, "protocol_return_time_s"), 0)

    def test_paired_sign_missingness_and_fixed_task_resampling(self):
        a, b = copy.deepcopy(self.row), copy.deepcopy(self.row)
        a["requests"], b["requests"] = 3, 7
        c, d = copy.deepcopy(a), copy.deepcopy(b)
        c["case"]["task"] = d["case"]["task"] = "OtherTask"
        c["requests"], d["requests"] = 10, 2
        result = stratified_difference([(a, b), (c, d)], lambda r: r["requests"], draws=100)
        self.assertEqual(result["mean_difference"], 2)
        self.assertEqual(result["ci95"], [2, 2])
        d["requests"] = None
        result = stratified_difference([(a, b), (c, d)], lambda r: r["requests"], draws=100)
        self.assertEqual(result["excluded_pairs"], 1)
        self.assertEqual(result["mean_difference"], -4)
        self.assertEqual(wilson(100, 100)[1], 1)
        self.assertLess(wilson(100, 100)[0], .97)

    def test_request_wait_missingness_and_zero_request_startup(self):
        row = copy.deepcopy(self.row)
        row["request_wait_s"] = {"known_sum": 8.5, "unknown_records": 1}
        self.assertIsNone(metric(row, "request_wait_s"))
        row["request_wait_s"]["unknown_records"] = 0
        self.assertEqual(metric(row, "request_wait_s"), 8.5)
        row["requests"] = 0
        row["request_wait_s"]["known_sum"] = 0
        self.assertEqual(metric(row, "request_wait_s"), 0)
        del row["request_wait_s"]
        self.assertIsNone(metric(row, "request_wait_s"))

    def test_repeat_patterns_preserve_unknown_and_missing(self):
        rows = []
        for rep, verdict in ((0, True), (1, False), (2, True)):
            row = copy.deepcopy(self.row)
            row["case"].update(method="pyrua", effort="high", panel="B0" if rep == 0 else "B3", repetition=rep)
            row["native_success"] = verdict
            rows.append(row)
        result = repetitions(rows)
        self.assertEqual(result["scenes"][0]["pattern"], "101")
        self.assertEqual(result["groups"][-1]["inconsistent_known_triplets"], 1)
        rows[-1]["native_success"] = None
        self.assertEqual(repetitions(rows)["scenes"][0]["pattern"], "10?")
        self.assertEqual(repetitions(rows[:-1])["scenes"][0]["pattern"], "10-")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            repetitions(rows + [rows[-1]])

    def test_partial_audit_cannot_publish_confirmatory_tests_or_drop_failures(self):
        report = copy.deepcopy(self.report)
        report["full_matrix_audited"] = False
        first = report["rows"][0]
        first["native_success"] = False
        result = analyze(report)
        self.assertEqual(result["paired_comparisons"], [])
        self.assertIn("withheld", result["interim_note"])
        key = tuple(first["case"][x] for x in ("panel", "method", "effort"))
        curve = [r for r in result["completion_curves"] if tuple(r[x] for x in ("panel", "method", "effort")) == key and r["seconds"] == 900][0]
        self.assertLess(curve["confirmed_by_threshold"], curve["attempted"])
        report["rows"].append(first)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analyze(report)

    def test_full_prespecified_pairing_on_synthetic_known_effects(self):
        # Synthetic test data only: never an experiment or published result.
        plan = json.loads((ROOT / "results/agent-evaluation-formal-v1-20261117/protocol.json").read_bytes())
        rows = []
        first_seed = plan["seeds"][0]
        for case in plan["cases"]:
            row = copy.deepcopy(self.row)
            row["case"] = case
            fail = (case["seed"] == first_seed and
                    ((case["panel"] == "B0" and case["method"] == "direct" and case["effort"] == "high")
                     or (case["panel"] == "B1" and case["method"] == "pyrua")))
            row["native_success"] = not fail
            rows.append(row)
        compared = paired_comparisons(rows)
        framework = next(r for r in compared if r["left"] == ("B0", "pyrua", "high") and r["right"] == ("B0", "direct", "high"))
        self.assertEqual(framework["paired_instances"], 100)
        self.assertEqual(framework["left_only_success"], 10)
        self.assertAlmostEqual(framework["success_difference"]["mean_difference"], .1)
        self.assertAlmostEqual(framework["exact_mcnemar_p"], 2/1024)
        robust = next(r for r in compared if r["left"] == ("B1", "pyrua", "high"))
        self.assertEqual(robust["right_only_success"], 10)
        self.assertAlmostEqual(robust["success_difference"]["mean_difference"], -.1)
        self.assertEqual(robust["resources_and_time"]["physical_success_time_s"]["excluded_pairs"], 10)


if __name__ == "__main__":
    unittest.main()
