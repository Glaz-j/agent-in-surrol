import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import repro.code_as_action
from repro.adaptive.blocks import response
from repro.library_runtime.transport import LibraryTransport
from repro.recovery.contract import RecoveryStepLimit
from tests.test_scheduled_runtime import STATE, motion


class LibraryRuntimeTest(unittest.TestCase):
    def make(self, root, method):
        backend = SimpleNamespace(count=5)
        backend.env_steps = lambda: backend.count
        def step(action):
            backend.count += 1
        backend._step = step
        event = motion()
        event["arguments"]["gripper"] = -1
        event["returned"]["log"]["result"] = {"reached": False, "final_dist": .005,
            "start_xyz": [0, 0, .2], "target_xyz": [0, 0, .22]}
        trace = SimpleNamespace(primitives=[event], backend=backend)
        robo = SimpleNamespace(n_arms=1, state=lambda arm: {**STATE, "step": backend.count})
        transport = LibraryTransport([response("print('suffix')", "suffix")], robo, trace, method=method,
            out=Path(root)/"a", task="NeedlePick", bundle_sha="a"*64, source_parent="b"*64,
            max_model_calls=2 if method == "fresh" else 0)
        return transport, backend

    @patch("repro.library_runtime.transport.asdict", lambda value: value)
    def test_helper_does_not_consume_cached_suffix_and_guard_is_restored(self):
        with tempfile.TemporaryDirectory() as root:
            t, b = self.make(root, "handwritten")
            original = b._step
            t("", {"messages": []}, 1)
            self.assertEqual((t.index, t.local_retries), (0, 1))
            for _ in range(6):
                b._step([0])
            with self.assertRaises(RecoveryStepLimit):
                b._step([0])
            t.close_helper()
            self.assertIs(b._step, original)
            self.assertTrue(t.stopped())
            self.assertEqual(t.helper_executions[0]["physical_steps"], 6)
            self.assertEqual(t.protocol_error, "RecoveryStepLimit")

    @patch("repro.library_runtime.transport.asdict", lambda value: value)
    def test_only_two_helpers_then_resume_suffix(self):
        with tempfile.TemporaryDirectory() as root:
            t, b = self.make(root, "handwritten")
            event = t.recorder.primitives[0]
            for _ in range(2):
                t("", {"messages": []}, 1)
                b._step([0])
                t.recorder.primitives.append(event)
            _, payload = t("", {"messages": []}, 1)
            code = json.loads(payload["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"])["code"]
            self.assertEqual(code, "print('suffix')")
            self.assertEqual((t.local_retries, t.model_calls, t.index), (2, 0, 1))
            self.assertEqual(len(t.accounting()["helper_executions"]), 2)

    def test_p0_never_queries_or_intervenes(self):
        with tempfile.TemporaryDirectory() as root:
            t, b = self.make(root, "p0")
            t.robo.state = lambda *a: self.fail("P0 must not monitor")
            t("", {"messages": []}, 1)
            self.assertEqual((t.local_retries, b.count), (0, 5))

    @patch("repro.library_runtime.transport.asdict", lambda value: value)
    def test_invalid_fresh_signature_is_charged_and_stops(self):
        def generated(raw, context, folder, **kwargs):
            folder.mkdir()
            (folder / "candidate.json").write_text(json.dumps({"cells": [{"code": "def wrong(ctx):\n    pass"}]}))
            return {"status": "valid_candidate", "wall_s": .1, "tokens": {"input_tokens": 10,
                "output_tokens": 5, "total_tokens": 15, "cached_input_tokens": 0, "reasoning_output_tokens": 0}}
        with tempfile.TemporaryDirectory() as root, patch("repro.library_runtime.transport.generate", generated):
            t, b = self.make(root, "fresh")
            t("", {"messages": []}, 1)
            self.assertEqual(t.protocol_error, "InvalidHelperSignature")
            self.assertEqual((t.model_calls, t.local_retries, b.count), (1, 0, 5))
            self.assertEqual(t.accounting()["total_tokens"], 15)
            self.assertTrue(t.stopped())


if __name__ == "__main__":
    unittest.main()
