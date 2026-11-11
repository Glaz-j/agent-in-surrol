import ast
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
import unittest

import repro.code_as_action
from repro.adaptive.blocks import segment, response
from repro.adaptive.monitor import assess, retry_code
from repro.adaptive.transport import ArbitrationTransport


def state(**extra):
    return {"arm": 0, "world_scale": 5., "step": 10, "steps_left": 40,
            "success": False, "truncated": False, "tip_pos": [0,0,.1],
            "grasp_point": [0,0,0], "object_pos": [0,0,0], "holding": False, **extra}


def event(grip=1, holding=False, residual=.02):
    return {"name": "move_to", "arguments": {"arm": 0, "gripper": grip, "step_clip": .04},
            "before": [state(tip_pos=[1,0,.1])], "after": [state(holding=holding)],
            "returned": {"log": {"result": {"reached": False, "terminated": False, "truncated": False,
                "target_xyz": [0,0,.1], "start_xyz": [1,0,.1], "final_dist": residual, "arm": 0}}}}


class SegmentationTests(unittest.TestCase):
    def test_preserves_statement_tree_and_compound_statements(self):
        code = "x = 1\nif x:\n    print(x)\nx += 1\nprint(x)"
        for mode in ("short", "adaptive"):
            blocks, _ = segment([response(code, "initial")], mode)
            recovered = []
            for block in blocks:
                recovered.extend(ast.parse(json.loads(block["tool_calls"][0]["function"]["arguments"])["code"]).body)
            self.assertEqual(ast.dump(ast.Module(recovered, [])), ast.dump(ast.parse(code)))

    def test_long_retains_complete_assistant_messages(self):
        original = [response("print(1)", "id")]
        self.assertEqual(segment(original, "long")[0], original)


class MonitorTests(unittest.TestCase):
    def test_both_ignore_terminal_failure_flag(self):
        for progress in (False, True):
            self.assertFalse(assess([event()], [state(success=True)], progress=progress)["alarm"])

    def test_phase_progress_preserves_safe_approach(self):
        self.assertTrue(assess([event()], [state()], progress=False)["alarm"])
        self.assertFalse(assess([event()], [state()], progress=True)["alarm"])

    def test_carry_remains_alarm_and_budget_limits_retry(self):
        move = event(grip=-1, holding=True, residual=.09)
        self.assertTrue(assess([move], [state(holding=True)], progress=True)["alarm"])
        self.assertIsNotNone(retry_code([move], [state(holding=True, steps_left=7)]))
        self.assertIsNone(retry_code([move], [state(holding=True, steps_left=4)]))

    def test_close_without_attachment_is_not_immediate_failure(self):
        move = event()
        move["name"] = "set_gripper"
        move["arguments"] = {"close": True}
        for progress in (False, True):
            self.assertFalse(assess([move], [state()], progress=progress)["alarm"])


class TransportTests(unittest.TestCase):
    def test_fixed_never_reads_extra_state_or_calls_provider(self):
        class NoState:
            def state(self, arm):
                raise AssertionError("fixed policy queried extra observation")
        class Trace:
            primitives = []
        with tempfile.TemporaryDirectory() as root:
            source = response("print(1)", "id")
            transport = ArbitrationTransport([source], NoState(), Trace(), method="fixed", out=Path(root)/"a")
            _, reply = transport("unused", {}, 1)
            self.assertEqual(reply["choices"][0]["message"], source)
            self.assertTrue(transport.stopped())
            self.assertEqual(transport.accounting()["model_calls"], 0)

    def test_provider_failure_stops_native_retry_loop(self):
        class Trace:
            primitives = []
        with tempfile.TemporaryDirectory() as root:
            def failed(raw, timeout):
                return 429, [], json.dumps({"error": "rate limited"}).encode()
            transport = ArbitrationTransport([], None, Trace(), method="online", out=Path(root)/"a", provider=failed)
            with self.assertRaises(ValueError):
                transport._model({"messages": []}, [], {}, 1)
            self.assertTrue(transport.stopped())
            self.assertEqual(transport.accounting()["model_calls"], 1)
            self.assertIsNone(transport.accounting()["total_tokens"])


if __name__ == "__main__":
    unittest.main()
