import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import complete_evaluation_effort_probe as continuation


class ContinuationTests(unittest.TestCase):
    def test_no_failed_index_replacement_and_stop_on_next_failure(self):
        first = {"index": 1, "status": "client_or_parse_error", "usage": None}
        plan = {"sha256": "frozen", "indices": list(range(2, 13)), "retained_failure": first}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (continuation.PLAN, continuation.SOURCE):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"committed")
            with patch.object(continuation, "ROOT", root), \
                 patch.object(continuation, "validate", return_value=plan), \
                 patch.object(continuation.subprocess, "check_output", return_value=b"committed"), \
                 patch.object(continuation.subprocess, "run") as worker:
                worker.return_value.returncode = 1
                continuation.run(root / "run")
                self.assertEqual(worker.call_count, 1)
                argv = worker.call_args.args[0]
                self.assertEqual(argv[argv.index("--index") + 1], "2")
                summary = json.loads((root / "run/summary.json").read_bytes())
                self.assertEqual(summary["attempts"][0], first)
                self.assertEqual(summary["attempts"][1]["index"], 2)
                self.assertEqual(summary["status"], "interrupted")
                self.assertFalse((root / "run/request_01").exists())
                with self.assertRaises(FileExistsError):
                    continuation.run(root / "run")
                self.assertEqual(worker.call_count, 1)


if __name__ == "__main__":
    unittest.main()
