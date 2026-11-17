import unittest
import hashlib
import json

from scripts.audit_agent_evaluation_codeact_blocks import inspect_blocks, inspect_episode


class ReceivedBlockAuditTests(unittest.TestCase):
    def test_received_duplicate_is_not_execution_duplication(self):
        text = "<execute>move()</execute><execute>move()</execute>"
        result = inspect_blocks([text], [text], ["move()", "move()"])
        self.assertEqual(result["responses_with_byte_identical_blocks"], [1])
        self.assertTrue(result["received_blocks_equal_executed_cells_in_order"])

    def test_execution_duplicate_without_received_duplicate_is_mismatch(self):
        text = "<execute>move()</execute>"
        result = inspect_blocks([text], [text], ["move()", "move()"])
        self.assertEqual(result["responses_with_byte_identical_blocks"], [])
        self.assertFalse(result["received_blocks_equal_executed_cells_in_order"])

    def test_transcript_transformation_is_detected_independently(self):
        raw = "<execute>move()</execute>"
        altered = raw + raw
        result = inspect_blocks([raw], [altered], ["move()"])
        self.assertFalse(result["raw_responses_equal_assistant_transcript"])
        self.assertTrue(result["received_blocks_equal_executed_cells_in_order"])

    def test_similarity_is_not_byte_identity(self):
        text = "<execute>x=1</execute><execute>x = 1</execute>"
        result = inspect_blocks([text], [text], ["x=1", "x = 1"])
        self.assertEqual(result["responses_with_multiple_blocks"], [1])
        self.assertEqual(result["responses_with_byte_identical_blocks"], [])

    def test_malformed_response_is_not_assumed_executed(self):
        text = "<execute>move()</execute><execute>"
        result = inspect_blocks([text], [text], [])
        self.assertEqual(result["malformed_response_indices"], [1])
        self.assertTrue(result["received_blocks_equal_executed_cells_in_order"])

    def episode(self, responses, transcript, cells):
        files = {}
        for index, status, body in responses:
            prefix = f"requests/request_{index:03d}/"
            files[prefix + "claim.json"] = json.dumps({"index": index}).encode()
            files[prefix + "record.json"] = json.dumps({"status": status}).encode()
            if body is not None:
                files[prefix + "response.body"] = json.dumps(body).encode()
        if transcript is not None:
            files["runtime/messages.json"] = json.dumps(transcript).encode()
        for i, cell in enumerate(cells, 1):
            files[f"workspace/cell_{i:03d}.py"] = cell.encode()
        sealed = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
        def read(name, expected):
            self.assertEqual(hashlib.sha256(files[name]).hexdigest(), expected)
            return files[name]
        return inspect_episode(read, sealed)

    def text(self, value):
        return {"choices": [{"message": {"content": value}}]}

    def test_provider_error_is_not_an_empty_assistant_message(self):
        text = "<execute>state()</execute>"
        result = self.episode([(1, "completed", self.text(text)),
            (2, "http_error", {"error": {"code": "request_timeout"}})],
            [{"role": "assistant", "content": text}], ["state()"])
        self.assertTrue(result["mapping_available"])
        self.assertTrue(result["raw_responses_equal_assistant_transcript"])
        self.assertFalse(result["complete_response_coverage"])
        self.assertEqual(result["nonassistant_or_missing_response_records"][0]["request_index"], 2)

    def test_boot_failure_does_not_get_vacuous_mapping_success(self):
        result = self.episode([], None, [])
        self.assertFalse(result["mapping_available"])
        self.assertIsNone(result["received_blocks_equal_executed_cells_in_order"])
        self.assertIsNone(result["raw_responses_equal_assistant_transcript"])

    def test_nontext_completed_response_requires_separate_review(self):
        result = self.episode([(1, "completed", self.text(None))], [], [])
        self.assertFalse(result["mapping_available"])
        self.assertEqual(result["nonassistant_or_missing_response_records"][0]["reason"], "completed_response_without_text")

    def test_missing_response_is_explicitly_incomplete(self):
        result = self.episode([(1, "attempted", None)], [], [])
        self.assertFalse(result["complete_response_coverage"])
        self.assertFalse(result["nonassistant_or_missing_response_records"][0]["response_body_present"])

    def test_original_request_index_survives_filtered_error_receipt(self):
        single = "<execute>state()</execute>"
        duplicate = "<execute>move()</execute><execute>move()</execute>"
        result = self.episode([(1, "completed", self.text(single)), (2, "http_error", None),
            (3, "completed", self.text(duplicate))],
            [{"role": "assistant", "content": t} for t in (single, duplicate)],
            ["state()", "move()", "move()"])
        self.assertEqual(result["responses_with_byte_identical_blocks"], [3])
        self.assertTrue(result["received_blocks_equal_executed_cells_in_order"])


if __name__ == "__main__":
    unittest.main()
