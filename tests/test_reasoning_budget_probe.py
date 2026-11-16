import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("probe", Path(__file__).resolve().parents[1] / "scripts/probe_reasoning_budget.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class ProbeTests(unittest.TestCase):
    def test_paired_inputs_change_only_effort(self):
        source = {"model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192,
                  "messages": [{"role": "tool", "content": "observed position: [1, 2, 3]"}],
                  "tools": [{"type": "function", "function": {"name": "python"}}]}
        raw = json.dumps(source).encode()
        low = json.loads(probe.request_bytes(raw, "low"))
        self.assertEqual(low.pop("reasoning_effort"), "low")
        self.assertEqual(low, {k: v for k, v in source.items() if k != "reasoning_effort"})
        with self.assertRaises(ValueError):
            probe.request_bytes(raw, "none")

    def test_error_stops_without_retry_and_retains_unknown_usage(self):
        cases = [{"index": i, "effort": "low", "historical_phase": "continuation"} for i in range(1, 9)]
        protocol = {"sha256": "frozen", "cases": cases, "per_request_process_timeout_s": 180}
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "probe"
            with patch.object(probe, "validate", return_value=protocol), patch.object(probe.subprocess, "run") as run:
                run.return_value.returncode = 1
                probe.run(Path(directory) / "protocol.json", out)
                self.assertEqual(run.call_count, 1)
                summary = json.loads((out / "summary.json").read_bytes())
                self.assertEqual(summary["status"], "interrupted")
                self.assertIsNone(summary["attempts"][0]["usage"])
                self.assertTrue((out / "request_01/claim.json").exists())
                with self.assertRaises(FileExistsError):
                    probe.run(Path(directory) / "protocol.json", out)
                self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
