import json
from pathlib import Path
import tempfile
import unittest

from scripts.report_efficiency_generation import audit, digest, sha


class GenerationCostTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.folder = self.root / "attempts/test/generation"
        self.request = self.root / "requests/test"
        self.folder.mkdir(parents=True)
        self.request.mkdir(parents=True)
        raw = json.dumps({"model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192}).encode()
        context = {"task": "NeedlePick"}
        (self.request / "request.body").write_bytes(raw)
        (self.folder / "request.body.json").write_bytes(raw)
        self.write(self.request / "context.json", context)
        manifest = {"slots": [{"id": "test", "task": "NeedlePick", "method": "profile", "replicate": 0,
                               "request_sha256": sha(raw), "context_sha256": digest(context)}]}
        manifest["sha256"] = digest(manifest)
        self.write(self.root / "manifest.json", manifest)
        self.write(self.folder.parent / "process.json", {"exit_code": 2, "timed_out": False})
        usage = {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120,
                 "prompt_tokens_details": None}
        response = json.dumps({"model": "gpt-6-astra", "usage": usage}).encode()
        (self.folder / "response.body").write_bytes(response)
        self.record = {"status": "invalid_candidate", "http_attempts": 1, "automatic_retries": 0,
                       "wall_s": 1., "request_sha256": sha(raw), "context_sha256": digest(context),
                       "response_sha256": sha(response), "response_bytes": len(response),
                       "response_body_complete": True, "response_body_archived": True,
                       "response_model": "gpt-6-astra", "provider_usage": usage,
                       "tokens": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120,
                                  "cached_input_tokens": None, "reasoning_output_tokens": None}}
        self.write(self.folder / "result.json", self.record)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, value):
        path.write_text(json.dumps(value), encoding="utf-8")

    def test_invalid_candidate_still_costs_tokens_and_missing_cache_unknown(self):
        report = audit(self.root)
        self.assertTrue(report["complete_valid"])
        self.assertEqual(report["tokens"]["total_tokens"]["reported_sum"], 120)
        self.assertEqual(report["tokens"]["cached_input_tokens"]["unknown_attempts"], 1)
        self.assertFalse(report["attempts"][0]["usable_candidate"])

    def test_reject_lowered_accounting(self):
        self.record["tokens"]["output_tokens"] = 0
        self.write(self.folder / "result.json", self.record)
        self.assertFalse(audit(self.root)["complete_valid"])

    def test_pending_is_not_complete(self):
        (self.folder.parent / "process.json").unlink()
        report = audit(self.root)
        self.assertFalse(report["complete_valid"])
        self.assertEqual(report["pending"], ["test"])

    def test_http_failure_is_retained_with_unknown_usage(self):
        raw = json.dumps({"error": {"code": "request_timeout"}}).encode()
        (self.folder / "response.body").write_bytes(raw)
        self.record.update(status="http_error", http_status=408, tokens=None,
                           provider_usage=None, response_sha256=sha(raw), response_bytes=len(raw))
        self.write(self.folder / "result.json", self.record)
        report = audit(self.root)
        self.assertTrue(report["complete_valid"])
        self.assertFalse(report["usage_complete"])
        self.assertEqual(report["http_failures"], 1)
        self.assertEqual(report["tokens"]["total_tokens"]["unknown_attempts"], 1)
        self.assertFalse(report["attempts"][0]["usable_candidate"])
        self.record["tokens"] = {"total_tokens": 0}
        self.write(self.folder / "result.json", self.record)
        self.assertFalse(audit(self.root)["complete_valid"])


if __name__ == "__main__":
    unittest.main()
