"""Counterexamples for timing missingness and joining independently bound inputs."""
import copy
import unittest

from scripts.summarize_agent_evaluation_phases import summarize


class PhaseTests(unittest.TestCase):
    def setUp(self):
        case = {"id": "case", "panel": "B0", "task": "task", "seed": 1,
                "method": "cap", "effort": "high"}
        batches = [{"batch_id": "batch", "archive_sha256": "archive", "audit_sha256": "audit"}]
        self.report = {"protocol_sha256": "protocol", "full_matrix_audited": False,
            "batches": copy.deepcopy(batches), "rows": [{"case": case, "result_sha256": "result",
                "native_success": False, "request_wait_s": {"known_sum": 10, "unknown_records": 0},
                "timing": {"protocol_return_time_s": 12}, "process": {"wall_s": 14}}]}
        self.index = {"protocol_sha256": "protocol", "full_matrix_audited": False,
            "batches": copy.deepcopy(batches), "rows": [{"case": copy.deepcopy(case),
                "source": {"result_sha256": "result", "archive": "batches/batch/evidence.tar.gz",
                           "archive_sha256": "archive"},
                "events": {"tool_turns_observed": True, "tool_turn_elapsed_s": 11}}]}

    def test_overlap_is_retained_without_subtracting_clocks(self):
        result = summarize(self.report, self.index)
        times = result["groups"][0]["times"]
        self.assertEqual(times["request_wait_s"]["known_sum"], 10)
        self.assertEqual(times["tool_turn_elapsed_s"]["known_sum"], 11)
        self.assertEqual(times["protocol_return_time_s"]["known_sum"], 12)
        self.assertIn("not additive", result["interpretation"])
        self.assertFalse(result["rows"][0]["native_success"])

    def test_unknown_request_wait_and_unavailable_tool_trace_are_not_zero(self):
        self.report["rows"][0]["request_wait_s"]["unknown_records"] = 1
        self.index["rows"][0]["events"]["tool_turns_observed"] = False
        result = summarize(self.report, self.index)
        for key in ("request_wait_s", "tool_turn_elapsed_s"):
            self.assertIsNone(result["rows"][0][key])
            self.assertEqual(result["groups"][0]["times"][key]["unknown"], 1)
            self.assertIsNone(result["groups"][0]["times"][key]["median_observed"])
        self.report["rows"][0]["request_wait_s"] = {"known_sum": 0, "unknown_records": 0}
        self.assertEqual(summarize(self.report, self.index)["rows"][0]["request_wait_s"], 0)

    def test_changed_or_duplicate_provenance_is_rejected(self):
        for change in ("protocol", "completeness", "batch", "duplicate_batch", "result", "archive", "missing", "duplicate_case"):
            with self.subTest(change=change):
                index = copy.deepcopy(self.index)
                if change == "protocol": index["protocol_sha256"] = "other"
                elif change == "completeness": index["full_matrix_audited"] = True
                elif change == "batch": index["batches"][0]["audit_sha256"] = "other"
                elif change == "duplicate_batch": index["batches"].append(index["batches"][0])
                elif change == "result": index["rows"][0]["source"]["result_sha256"] = "other"
                elif change == "archive": index["rows"][0]["source"]["archive_sha256"] = "other"
                elif change == "missing": index["rows"] = []
                elif change == "duplicate_case": index["rows"].append(index["rows"][0])
                with self.assertRaises(ValueError): summarize(self.report, index)


if __name__ == "__main__":
    unittest.main()
