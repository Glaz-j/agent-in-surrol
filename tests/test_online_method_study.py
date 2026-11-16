import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from repro.online_methods.study import public_messages, validate_freeze, digest


class StudyTests(unittest.TestCase):
    def test_reflection_uses_only_actual_model_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "arbitration/model_01"
            folder.mkdir(parents=True)
            (folder / "request.body").write_text(json.dumps({"messages": [
                {"role": "user", "content": "public task"},
                {"role": "tool", "content": "observed state"}]}), encoding="utf-8")
            (folder / "response.body").write_text(json.dumps({"choices": [{"message": {
                "role": "assistant", "content": None, "reasoning_content": "private reasoning",
                "tool_calls": [{"function": {"name": "finish"}}]}}]}), encoding="utf-8")
            (root / "public_trace.json").write_text('{"host_internal": "not model-visible"}', encoding="utf-8")
            value = json.dumps(public_messages(root))
            self.assertIn("observed state", value)
            self.assertIn("finish", value)
            self.assertNotIn("host_internal", value)
            self.assertNotIn("private reasoning", value)

    def test_freeze_mutation_rejected_before_dependency_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "freeze.json"
            freeze = {"limits": {"episode_evaluations": 50}}
            freeze["sha256"] = digest(freeze)
            freeze["limits"]["episode_evaluations"] = 500
            path.write_text(json.dumps(freeze), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "freeze content changed"):
                validate_freeze(path)

    def test_changed_source_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "freeze.json"
            freeze = {"sources": {"worker.py": "old"}}
            freeze["sha256"] = digest(freeze)
            path.write_text(json.dumps(freeze), encoding="utf-8")
            with patch("repro.online_methods.study.source_files", return_value={"worker.py": "new"}):
                with self.assertRaisesRegex(ValueError, "source changed"):
                    validate_freeze(path)


if __name__ == "__main__":
    unittest.main()
