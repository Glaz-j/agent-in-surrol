from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import run_agent_evaluation_campaign_sequence as sequence


class SequenceTests(unittest.TestCase):
    def test_infrastructure_stop_does_not_advance_or_acknowledge(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(sequence, "validate", return_value={"batches": [0, 1]}), \
                    patch.object(sequence, "run", return_value={"batch_attempted_in_full": True, "stop_reason": "infrastructure"}) as dispatch, \
                    patch.object(sequence, "audit_batch") as audit:
                result = sequence.run_sequence(Path(tmp) / "plan.json", tmp, 0)
                self.assertEqual(result["status"], "stopped_for_review")
                self.assertEqual(dispatch.call_count, 1)
                self.assertEqual(dispatch.call_args.kwargs, {})
                audit.assert_not_called()

    def test_each_successful_dispatch_is_audited_before_next(self):
        with tempfile.TemporaryDirectory() as tmp:
            events = []
            def dispatch(protocol, root, index):
                events.append(("run", index))
                return {"batch_attempted_in_full": True, "stop_reason": "complete"}
            def audit(protocol, root, index):
                events.append(("audit", index))
                return {"batch_id": f"batch_{index:03d}_B0", "attempted_in_full": True,
                        "attempted": 30, "native_successes": 29, "requests": 100}
            with patch.object(sequence, "validate", return_value={"batches": [0, 1]}), \
                    patch.object(sequence, "run", side_effect=dispatch), patch.object(sequence, "audit_batch", side_effect=audit):
                result = sequence.run_sequence(Path(tmp) / "plan.json", tmp, 0)
            self.assertEqual(events, [("run", 0), ("audit", 0), ("run", 1), ("audit", 1)])
            self.assertEqual(result["audited_batch_indices"], [0, 1])
            self.assertFalse(result["paper_complete"])


if __name__ == "__main__":
    unittest.main()
