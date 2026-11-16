import unittest

from scripts.audit_agent_evaluation_codeact_blocks import inspect_blocks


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


if __name__ == "__main__":
    unittest.main()
