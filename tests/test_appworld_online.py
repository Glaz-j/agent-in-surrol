"""Contract checks for the adapter; these tests use no model and no task data."""
import json
from pathlib import Path
import tempfile
import unittest

from repro.appworld_online.bridge import AppWorldToolkit, worker_environment
from repro.appworld_online.episode import RecordedTransport, usage_totals
from repro.appworld_online.study import data_identity, select_tasks
from pyrualean.openai_runtime import run_openai_agent


def config(cap=1):
    return {"mode": "scripted", "model": "SCRIPTED_NO_MODEL", "effort": "low", "max_model_calls": cap}


def payload(calls, usage=None):
    return json.dumps({"model": "SCRIPTED_NO_MODEL", "choices": [{"message": {
        "role": "assistant", "content": None, "tool_calls": [
            {"id": f"call_{i}", "type": "function", "function": {"name": name,
             "arguments": json.dumps(arguments)}} for i, (name, arguments) in enumerate(calls)
        ]}, "finish_reason": "tool_calls"}], "usage": usage or {
            "prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}).encode()


class Bridge:
    def __init__(self):
        self.codes = []
        self.terminated = False

    def request(self, command, code):
        self.codes.append(code)
        return {"output": "Execution failed. Traceback:\nRuntimeError: after completion"
                if code == "complete" else "ok", "task_declared_complete": code == "complete"}

    def terminate(self):
        self.terminated = True


class AdapterTests(unittest.TestCase):
    def test_selection_excludes_all_preflight_variants(self):
        self.assertEqual(select_tasks(["82e2fac_1", "82e2fac_2", "82e2fac_3", "abc_1", "abc_2", "def_1"]),
                         ["abc_1", "def_1"])

    def test_runtime_bytecode_does_not_change_frozen_data_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("data/version.txt", "data/datasets/train.txt", "data/tasks/abc_1/ground_truth/evaluation.py"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
            before = data_identity(root, ["abc_1"])
            cache = root / "data/tasks/abc_1/ground_truth/__pycache__/evaluation.pyc"
            cache.parent.mkdir()
            cache.write_bytes(b"runtime generated cache")
            self.assertEqual(data_identity(root, ["abc_1"]), before)
            (root / "data/tasks/abc_1/ground_truth/evaluation.py").write_text("changed evaluator")
            self.assertNotEqual(data_identity(root, ["abc_1"]), before)

    def test_missing_usage_is_unknown(self):
        rows = [{"usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15,
                           "cached_input_tokens": None, "reasoning_output_tokens": None}}]
        result = usage_totals(rows)
        self.assertIsNone(result["cached_input_tokens"])
        self.assertIsNone(result["uncached_input_tokens"])
        self.assertEqual(result["output_tokens"], 5)
        self.assertIsNone(usage_totals(rows + [{"usage": None}])["output_tokens"])

    def test_child_environment_does_not_inherit_provider_credentials(self):
        self.assertEqual(set(worker_environment()) -
                         {"PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "PYTHONPATH", "PYTHONUNBUFFERED"}, set())
        self.assertNotIn("OPENAI_API_KEY", worker_environment())

    def test_completion_side_effect_blocks_new_code_but_allows_finish(self):
        bridge = Bridge()
        toolkit = AppWorldToolkit(bridge)
        self.assertIn("error", toolkit.execute_tool("python", {"code": "complete"}).result)
        self.assertTrue(toolkit.task_declared_complete)
        self.assertFalse(toolkit._reported_success())
        self.assertIn("error", toolkit.execute_tool("python", {"code": "more"}).result)
        self.assertEqual(bridge.codes, ["complete"])
        toolkit.execute_tool("finish", {"status": "success", "summary": "done"})
        self.assertIsNotNone(toolkit.finish)
        toolkit.execute_tool("python", {"code": "after_finish"})
        self.assertEqual(bridge.codes, ["complete"])

    def test_final_allowed_reply_executes_entire_tool_batch(self):
        bridge = Bridge()
        toolkit = AppWorldToolkit(bridge)
        with tempfile.TemporaryDirectory() as folder:
            provider_calls = []
            def provider(raw, timeout):
                provider_calls.append(raw)
                return 200, [], payload([("python", {"code": "one"}), ("python", {"code": "two"})])
            transport = RecordedTransport(folder, config(), base_url="http://unused.invalid/v1",
                                          api_key=None, provider=provider)
            result = run_openai_agent("synthetic", [], toolkit, model="SCRIPTED_NO_MODEL",
                base_url="http://unused.invalid/v1", api_key=None, max_turns=None, budget_s=5,
                out_dir=Path(folder) / "native", tool_choice="required", nudges=0, retries=0,
                extra_body={"reasoning_effort": "low"}, transport=transport, should_stop=transport.stopped)
            self.assertEqual(len(provider_calls), 1)
            self.assertEqual(bridge.codes, ["one", "two"])
            self.assertIsNone(toolkit.finish)
            self.assertEqual(result["requests"], 1)

    def test_provider_failure_is_preserved_and_never_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            calls = []
            def provider(raw, timeout):
                calls.append(raw)
                return 429, [], b'{"error":{"message":"synthetic rate limit"}}'
            transport = RecordedTransport(folder, config(4), base_url="http://unused.invalid/v1",
                                          api_key=None, provider=provider)
            run_openai_agent("synthetic", [], AppWorldToolkit(Bridge()), model="SCRIPTED_NO_MODEL",
                base_url="http://unused.invalid/v1", api_key=None, max_turns=None, budget_s=5,
                out_dir=Path(folder) / "native", nudges=0, retries=0,
                extra_body={"reasoning_effort": "low"}, transport=transport, should_stop=transport.stopped)
            self.assertEqual(len(calls), 1)
            self.assertTrue(transport.failed)
            record = json.loads((Path(folder) / "request-001/record.json").read_bytes())
            self.assertEqual(record["http_status"], 429)
            self.assertEqual(record["status"], "provider_error")
            self.assertIsNone(record["usage"])
            self.assertTrue((Path(folder) / "request-001/response.body").exists())


if __name__ == "__main__":
    unittest.main()
