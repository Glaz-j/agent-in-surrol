"""Probe gates tested without an API call or robot execution."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import probe_evaluation_effort as probe


class EvaluationEffortProbeTests(unittest.TestCase):
    def test_three_levels_change_only_effort_not_context(self):
        source = {"model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192,
                  "messages": [{"role": "tool", "content": "observed position: [1, 2, 3]"}],
                  "tools": [{"type": "function", "function": {"name": "python"}}]}
        for effort in ("low", "medium", "high"):
            body = json.loads(probe.request_bytes(json.dumps(source).encode(), effort))
            self.assertEqual(body.pop("reasoning_effort"), effort)
            self.assertEqual(body, {k: v for k, v in source.items() if k != "reasoning_effort"})
        with self.assertRaises(ValueError):
            probe.request_bytes(json.dumps(source).encode(), "none")

    def test_unpushed_protocol_prevents_output_creation_and_request(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "protocol.json"
            protocol_path.write_bytes(b"frozen")
            protocol = {"dependencies": {}}
            with patch.object(probe, "ROOT", root), patch.object(probe, "validate", return_value=protocol), \
                 patch.object(probe.subprocess, "check_output", side_effect=[b"frozen", b"new", b"old"]), \
                 patch.object(probe.subprocess, "run") as worker:
                with self.assertRaisesRegex(ValueError, "Push protocol"):
                    probe.run(protocol_path, root / "run")
                worker.assert_not_called()
                self.assertFalse((root / "run").exists())

    def test_worker_failure_is_retained_and_stops_without_retry(self):
        cases = [{"index": i, "effort": "medium", "historical_phase": "continuation"}
                 for i in range(1, 13)]
        protocol = {"sha256": "frozen", "cases": cases,
                    "dependencies": {}, "per_request_process_timeout_s": 180}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "protocol.json"
            protocol_path.write_bytes(b"frozen")
            with patch.object(probe, "ROOT", root), patch.object(probe, "validate", return_value=protocol), \
                 patch.object(probe.subprocess, "check_output", return_value=b"frozen"), \
                 patch.object(probe.subprocess, "run") as worker:
                worker.return_value.returncode = 1
                probe.run(protocol_path, root / "run")
                self.assertEqual(worker.call_count, 1)
                summary = json.loads((root / "run/summary.json").read_bytes())
                self.assertEqual(summary["status"], "interrupted")
                self.assertIsNone(summary["attempts"][0]["usage"])
                self.assertFalse(summary["generated_code_executed"])
                with self.assertRaises(FileExistsError):
                    probe.run(protocol_path, root / "run")
                self.assertEqual(worker.call_count, 1)


if __name__ == "__main__":
    unittest.main()
