import copy
import unittest

from scripts.audit_gepa_development import TOKEN_FIELDS, token_totals, validation_rounds


class AuditTests(unittest.TestCase):
    def fixture(self):
        cases = [{"id": f"case_{i}", "split": "optimizer_validation"} for i in range(10)]
        candidate = {"operating_policy": ""}
        rows = [{"case": case, "candidate": candidate, "score": 1.0, "success": True,
                 "protocol_complete": True, "model_calls": 40, "execution_s": 1,
                 "tokens": {k: {"known_sum": 0, "unknown_records": 0} for k in TOKEN_FIELDS}} for case in cases]
        optimizer = {"candidates": [candidate], "val_aggregate_scores": [1.0],
                     "val_subscores": [{str(i): 1.0 for i in range(10)}]}
        return cases, rows, optimizer

    def test_duplicate_task_does_not_count_as_full_coverage(self):
        cases, rows, optimizer = self.fixture()
        self.assertEqual(validation_rounds(rows, cases, optimizer)[0]["successes"], 10)
        altered = copy.deepcopy(rows)
        altered[-1]["case"] = altered[0]["case"]
        with self.assertRaisesRegex(ValueError, "missing/duplicate"):
            validation_rounds(altered, cases, optimizer)

    def test_aggregate_agreement_does_not_hide_per_case_mismatch(self):
        cases, rows, optimizer = self.fixture()
        optimizer["val_subscores"][0]["0"] = 0.0
        optimizer["val_subscores"][0]["1"] = 2.0
        with self.assertRaisesRegex(ValueError, "per-case score"):
            validation_rounds(rows, cases, optimizer)

    def test_optional_usage_stays_unknown(self):
        result = token_totals([{"tokens": {"input_tokens": 100, "output_tokens": 3,
                                "total_tokens": 103, "cached_input_tokens": None, "reasoning_output_tokens": None}}])
        self.assertEqual(result["uncached_input_tokens"], {"known_sum": 0, "unknown_records": 1})
        self.assertEqual(result["reasoning_output_tokens"]["unknown_records"], 1)


if __name__ == "__main__":
    unittest.main()
