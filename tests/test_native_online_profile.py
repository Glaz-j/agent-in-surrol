import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.profile_native_online import analyze_episode, code_features, sha, stats, token_summary


class ProfileTests(unittest.TestCase):
    def test_unknown_usage_stays_unknown_and_uncached_requires_both_fields(self):
        rows = [{"tokens": {"input_tokens": 100, "cached_input_tokens": 80, "total_tokens": 110}},
                {"tokens": None}, {"tokens": {"input_tokens": 50}}]
        summary = token_summary(rows)
        self.assertEqual(summary["input_tokens"], {"known_sum": 150, "unknown_records": 1})
        self.assertEqual(summary["uncached_input_tokens"], {"known_sum": 20, "unknown_records": 2})
        self.assertEqual(summary["total_tokens"]["unknown_records"], 2)

    def test_syntax_cannot_infer_calls_from_strings(self):
        features = code_features("print('robo.move_to([0,0,0])')\nif ready: robo.state()")
        self.assertEqual(features["robo_calls"], {"state": 1})
        self.assertTrue(features["has_if"])
        self.assertFalse(code_features("if:")["parseable"])

    def fixture(self, root):
        case = {"id": "case", "task": "NeedlePick", "seed": 1, "condition": "clean",
                "policy": "online", "analysis_group": "native_stress"}
        folder = root / "case"
        call = folder / "arbitration/model_01"
        call.mkdir(parents=True)
        def write(path, value):
            path.write_text(json.dumps(value), encoding="utf-8")
        write(call / "request.body", {"messages": [{"role": "user", "content": "task"}]})
        record = {"attempt": 1, "status": "provider_error", "tokens": None,
                  "request_sha256": sha(call / "request.body"), "wall_s": 2.0}
        write(call / "record.json", record)
        write(folder / "arbitration/decisions.jsonl", {"action": "model", "assessment": {"reason": "native_request_passthrough"}})
        write(folder / "tool_turns.json", [])
        (folder / "calls.jsonl").write_text("", encoding="utf-8")
        write(folder / "process.json", {"wall_s": 3.0})
        seals = {str(p.relative_to(folder)): sha(p) for p in folder.rglob("*") if p.is_file()}
        result = {**case, "method": "online", "status": "provider_error", "success": False,
                  "accounting": {"cached_responses_consumed": 0, "local_retries": 0, "model_calls": 1,
                                 "model_wait_s": 2.0, "model_records": [record]},
                  "env_steps": 0, "total_wall_s": 3.0, "evidence_sha256": seals}
        write(folder / "result.json", result)
        historical = {"result_sha256": sha(folder / "result.json"), "model_calls": 1,
                      "request_usage": {k: {"reported_sum": v["known_sum"], "unknown_records": v["unknown_records"]}
                                        for k, v in token_summary([record]).items()}}
        return case, historical, call

    def test_provider_failure_accounted_and_tampered_request_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case, historical, call = self.fixture(root)
            episode, rows = analyze_episode(case, historical, root)
            self.assertEqual(episode["model_calls"], 1)
            self.assertIsNone(rows[0]["tokens"])
            self.assertEqual(rows[0]["phase"], "provider_error")
            (call / "request.body").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "changed evidence"):
                analyze_episode(case, historical, root)


if __name__ == "__main__":
    unittest.main()
