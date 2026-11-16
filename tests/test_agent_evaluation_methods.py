"""Mechanism and accounting contracts; no external model or robot simulator."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_paired_runtime import FakeRobot
from pyrualean.arms import ArmToolkit
from repro.paired.primitive_tools import PrimitiveToolkit
from repro.agent_evaluation.methods import run_method, validate_helper, GenerationError
from repro.agent_evaluation.transport import MeteredTransport, RequestBudgetExhausted


def response(message, *, status=200, usage=True, model="gpt-6-astra"):
    payload = {"model": model, "choices": [{"message": message, "finish_reason": "stop"}]}
    if usage:
        payload["usage"] = {"prompt_tokens": 100, "completion_tokens": 5, "total_tokens": 105,
                            "prompt_tokens_details": {"cached_tokens": 80},
                            "completion_tokens_details": {"reasoning_tokens": 2}}
    return status, {}, json.dumps(payload).encode()


class MethodTests(unittest.TestCase):
    def test_react_thought_and_motion_share_one_reply_without_extra_observation(self):
        from repro.agent_evaluation.react import ReActToolkit
        calls = [{"id": str(i), "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}
                 for i, (name, args) in enumerate((("think", {"thought": "Move once and check the outcome."}),
                   ("move", {"delta": 2}), ("finish", {"status": "success", "summary": "done"})))]
        with tempfile.TemporaryDirectory() as directory:
            root, robot = Path(directory), FakeRobot()
            _, meter, seen = self.make(root, robot, [response({"content": None, "tool_calls": calls})], cap=1)
            toolkit = ReActToolkit(robot, workspace=root / "react-workspace", feedback="pure", images="on-demand")
            result = run_method("react", "test", [], toolkit, meter, root / "runtime")
            self.assertEqual(result["status"], "completed")
            self.assertEqual(len(seen), 1)
            self.assertEqual(robot.position, 2)
            self.assertEqual(robot._backend.steps, 1)
            self.assertEqual(len(toolkit.thoughts), 1)
            self.assertEqual(toolkit.turns[0]["env_steps"], 0)
            messages = json.loads((root / "runtime/messages.json").read_bytes())
            think_result = next(m for m in messages if m.get("tool_call_id") == "0")
            self.assertEqual(json.loads(think_result["content"]), {"observation": "OK."})

    def test_killed_request_is_retained_as_unknown_usage(self):
        from repro.agent_evaluation.study import receipt_accounting
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "requests/request_001"
            folder.mkdir(parents=True)
            (folder / "claim.json").write_text(json.dumps({"index": 1, "usage": None}), encoding="utf-8")
            self.assertEqual(receipt_accounting(root), {"client_attempts": 1,
                             "known_total_tokens": 0, "unknown_usage_attempts": 1})

    def test_all_five_prompts_share_information_budget_and_scoring(self):
        from pyrualean.prompt import TaskCard
        from pyrualean.robots import get_adapter
        from repro.agent_evaluation.prompts import build_prompts
        for suite, task, steps in (("surrol", "NeedleReach", 50), ("surrol_ecm", "ActiveTrack", 500)):
            card = TaskCard(suite=suite, task=task, seed=0, task_language="perform the task",
                            object_names=["target"], max_env_steps=steps, robot=suite)
            prompts, metadata = build_prompts(card, get_adapter(suite))
            sections = [p[p.index("# Shared task scoring"):] for p in prompts.values()]
            self.assertEqual(len(set(sections)), 1)
            self.assertIn("100 total model requests", sections[0])
            self.assertNotIn("Every model request uses tool_choice=required", sections[0])
            self.assertEqual(len(metadata["prompt_sha256"]), 5)
            if task == "ActiveTrack":
                self.assertIn("completing all 500 simulator steps", sections[0])

    def make(self, root, robot, replies, *, cap=100, direct=False):
        seen = []
        def provider(raw, timeout):
            seen.append({"body": json.loads(raw), "position": robot.position})
            return replies[len(seen) - 1]
        transport = MeteredTransport(out=root / "requests", base_url="http://local.test/v1",
            api_key="test-key-not-in-body", effort="medium", max_requests=cap, provider=provider)
        cls = PrimitiveToolkit if direct else ArmToolkit
        options = {} if direct else {"arm": "cells"}
        toolkit = cls(robot, workspace=root / "workspace", feedback="pure", images="on-demand", **options)
        return toolkit, transport, seen

    def test_codeact_keeps_variables_and_partial_physical_effects_after_error(self):
        replies = [response({"content": text}) for text in (
            '<execute>x = 2\nrobo.move(1)\nraise ValueError("repair me")</execute>',
            '<execute>robo.move(x)</execute>', 'Finished.')]
        with tempfile.TemporaryDirectory() as directory:
            root, robot = Path(directory), FakeRobot()
            toolkit, meter, seen = self.make(root, robot, replies)
            result = run_method("codeact", "test", [], toolkit, meter, root / "runtime")
            self.assertEqual(result["status"], "completed")
            self.assertEqual(robot.position, 3)
            self.assertEqual([r["position"] for r in seen], [0, 1, 3])
            self.assertIn("ValueError", str(seen[1]["body"]["messages"]))
            self.assertEqual(meter.accounting()["client_attempts"], 3)
            self.assertEqual(meter.accounting()["usage"]["total_tokens"]["known_sum"], 315)

    def test_cap_recurses_and_charges_helpers_before_any_robot_action(self):
        replies = [response({"content": text}) for text in (
            'approach(2)',
            'def approach(distance):\n    advance(distance)',
            'def advance(distance):\n    robo.move(distance)')]
        with tempfile.TemporaryDirectory() as directory:
            root, robot = Path(directory), FakeRobot()
            toolkit, meter, seen = self.make(root, robot, replies, cap=3)
            result = run_method("cap", "test", [], toolkit, meter, root / "runtime")
            self.assertEqual(result["status"], "completed")
            self.assertEqual(robot.position, 2)
            self.assertEqual([r["position"] for r in seen], [0, 0, 0])
            self.assertEqual(meter.accounting()["roles"], {"policy_generation": 1, "helper_generation": 2})
            self.assertFalse(result["post_execution_llm_repair"])

    def test_cap_cannot_bypass_budget_with_recursive_helper_requests(self):
        replies = [response({"content": 'approach(2)'}),
                   response({"content": 'def approach(distance):\n    advance(distance)'})]
        with tempfile.TemporaryDirectory() as directory:
            root, robot = Path(directory), FakeRobot()
            toolkit, meter, seen = self.make(root, robot, replies, cap=2)
            result = run_method("cap", "test", [], toolkit, meter, root / "runtime")
            self.assertEqual(result["status"], "request_budget")
            self.assertEqual(robot.position, 0)
            self.assertEqual(len(seen), 2)

    def test_direct_last_response_keeps_legal_batch_and_finish(self):
        calls = [{"id": str(i), "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}
                 for i, (name, args) in enumerate((('move', {'delta': 1}), ('move', {'delta': 2}),
                   ('finish', {'status': 'success', 'summary': 'done'})))]
        with tempfile.TemporaryDirectory() as directory:
            root, robot = Path(directory), FakeRobot()
            toolkit, meter, seen = self.make(root, robot, [response({"content": None, "tool_calls": calls})], cap=1, direct=True)
            result = run_method("direct", "test", [], toolkit, meter, root / "runtime")
            self.assertEqual(result["status"], "completed")
            self.assertEqual(robot.position, 3)
            self.assertEqual(len(seen), 1)
            self.assertIsNotNone(toolkit.finish)

    def test_provider_failure_stops_and_retains_reported_cost(self):
        with tempfile.TemporaryDirectory() as directory:
            root, robot = Path(directory), FakeRobot()
            toolkit, meter, seen = self.make(root, robot, [response({}, status=429)])
            result = run_method("pyrua", "test", [], toolkit, meter, root / "runtime")
            self.assertEqual(result["status"], "provider_error")
            self.assertEqual(meter.accounting()["usage"]["total_tokens"]["known_sum"], 105)
            self.assertEqual(len(seen), 1)
            self.assertEqual(robot.position, 0)

    def test_unknown_usage_is_not_zero_cost_and_wrong_model_never_acts(self):
        with tempfile.TemporaryDirectory() as directory:
            root, robot = Path(directory), FakeRobot()
            toolkit, meter, seen = self.make(root, robot, [response({"content": '<execute>robo.move(9)</execute>'}, usage=False, model="wrong")])
            result = run_method("codeact", "test", [], toolkit, meter, root / "runtime")
            self.assertEqual(result["status"], "provider_error")
            self.assertEqual(robot.position, 0)
            self.assertEqual(meter.accounting()["usage"]["total_tokens"]["unknown_records"], 1)

    def test_helper_preparation_rejects_executable_definition_expressions(self):
        for source in ('def f(x=robo.move(9)):\n    pass', '@robo.move(9)\ndef f():\n    pass',
                       'def f(x: robo.move(9)):\n    pass', 'robo.move(9)\ndef f():\n    pass'):
            with self.assertRaises(GenerationError):
                validate_helper(source, "f")


if __name__ == "__main__":
    unittest.main()
