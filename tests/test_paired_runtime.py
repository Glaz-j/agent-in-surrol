"""No provider calls and no held-out evaluation; uses the actual upstream loop."""
from __future__ import annotations

import json
import hashlib
import io
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "resources/external/PyRUA-Lean-main/src"),
                str(Path(__file__).resolve().parent)]

from pyrualean._backend import Ledger, EpisodeFinished
from pyrualean.arms import ArmToolkit
from repro.paired.primitive_tools import PrimitiveToolkit
from repro.paired.runtime import run_paired_runtime, paired_prompts


class FakeBackend:
    def __init__(self):
        self.steps = 0
        self.position = 0
        self.cancelled = False

    def env_steps(self):
        return self.steps

    def solved(self):
        return False

    def cancel(self):
        self.cancelled = True


class FakeRobot:
    NAME = "fake"
    ABSENT_MEMBERS = frozenset({"done", "image", "artifact", "world_map", "show"})
    ON_MOTION_IMAGES = ()
    VLA_PRIMITIVES = ()
    _primitives = "full"

    def __init__(self):
        self._backend = FakeBackend()
        self._ledger = Ledger()
        self._reason = None

    @property
    def position(self) -> int:
        """Public measured position."""
        return self._backend.position

    def move(self, delta: int = 1) -> dict:
        """Move by delta in one simulator step."""
        if self._backend.cancelled:
            raise EpisodeFinished(self._reason or "cancelled")
        record = self._ledger.open("move", {"delta": delta}, stateful=True)
        self._backend.position += delta
        self._backend.steps += 1
        record.ok, record.env_steps = True, 1
        return {"position": self.position}

    def state(self) -> dict:
        """Read public state without simulation steps."""
        record = self._ledger.open("state", {}, stateful=False)
        record.ok = True
        return self._summary_dict()

    def _summary_dict(self):
        return {"position": self.position, "step": self._backend.steps}

    def _reported_success(self):
        return False

    def _take_show_requests(self):
        return []

    def _show_artifacts(self, requested):
        return []

    def _stop_episode(self, reason):
        self._reason = reason
        self._backend.cancel()


class ImageRobot(FakeRobot):
    ABSENT_MEMBERS = frozenset({"done", "world_map"})
    CAMERAS = ("synthetic",)
    ON_MOTION_IMAGES = ("synthetic.png",)

    def __init__(self):
        super().__init__()
        self._requests = []

    def artifact(self, name: str, *, step: int = -1) -> bytes:
        from PIL import Image
        output = io.BytesIO()
        Image.new("RGB", (4, 3), (30, 60, 90)).save(output, format="PNG")
        record = self._ledger.open("artifact", {"name": name, "step": step}, stateful=False)
        record.ok = True
        return output.getvalue()

    def image(self, camera: str = "synthetic"):
        import numpy as np
        from PIL import Image
        return np.asarray(Image.open(io.BytesIO(self.artifact("synthetic.png"))).convert("RGB"))

    def show(self, camera: str):
        self._requests.append(camera)

    def _take_show_requests(self):
        requested, self._requests = self._requests, []
        return requested

    def _show_artifacts(self, requested):
        return ["synthetic.png" for camera in requested]


def reply(*calls, text=None):
    return 200, {"choices": [{"message": {"content": text, "tool_calls": [
        {"id": f"call_{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}
        for i, (name, args) in enumerate(calls)
    ]}, "finish_reason": "tool_calls" if calls else "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5}}


class ScriptedTransport:
    def __init__(self, replies):
        self.replies = list(replies)
        self.bodies = []

    def __call__(self, url, body, timeout_s):
        self.bodies.append(body.copy())
        if not self.replies:
            raise AssertionError("unexpected additional model request")
        return self.replies.pop(0)


class PrimitiveProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def toolkit(self, interface="primitive_tools", cap=None, label="one"):
        robot = FakeRobot()
        if interface == "cells":
            return ArmToolkit(robot, arm="cells", workspace=self.root / label / "workspace",
                              max_turns=cap, images="none", feedback="rich")
        return PrimitiveToolkit(robot, workspace=self.root / label / "workspace",
                                max_turns=cap, images="none", feedback="rich")

    def run_script(self, toolkit, responses, interface="primitive_tools", budget=1, cap=None, label="run"):
        transport = ScriptedTransport(responses)
        result = run_paired_runtime(toolkit, "Shared task", [], interface=interface,
                                   transport=transport, out_dir=self.root / label, model_reply_budget=budget,
                                   max_decisions=cap, sleep=lambda seconds: None)
        return result, transport

    def test_final_allowed_reply_executes_entire_tool_batch(self):
        toolkit = self.toolkit()
        result, transport = self.run_script(toolkit, [reply(("move", {"delta": 2}), ("move", {"delta": 3}))])
        self.assertEqual(result["successful_model_replies"], 1)
        self.assertEqual(result["http_attempts"], 1)
        self.assertEqual(result["interface_calls_executed"], 2)
        self.assertEqual(result["env_steps"], 2)
        self.assertEqual(toolkit.robo.position, 5)
        self.assertEqual(len(transport.bodies), 1)

    def test_cells_and_tools_share_reply_budget_and_physical_operations(self):
        tools = self.toolkit(label="tools")
        cells = self.toolkit(interface="cells", label="cells")
        tool_result, _ = self.run_script(tools, [reply(("move", {"delta": 2}), ("move", {"delta": 3}))], label="t")
        cell_result, _ = self.run_script(cells, [reply(("python", {"code": "robo.move(2); robo.move(3)"}))],
                                         interface="cells", label="c")
        for key in ("successful_model_replies", "http_attempts", "primitive_calls", "stateful_primitive_calls", "env_steps"):
            self.assertEqual(tool_result[key], cell_result[key])
        self.assertEqual(tool_result["interface_calls_executed"], 2)
        self.assertEqual(cell_result["interface_calls_executed"], 1)

    def test_retry_attempts_are_not_mistaken_for_model_replies(self):
        toolkit = self.toolkit()
        result, transport = self.run_script(toolkit, [(503, {"error": "temporary"}), reply(("move", {}))])
        self.assertEqual(result["http_attempts"], 2)
        self.assertEqual(result["successful_model_replies"], 1)
        self.assertEqual(result["env_steps"], 1)
        self.assertTrue(all(body["tool_choice"] == "required" for body in transport.bodies))
        self.assertTrue(all(body["reasoning_effort"] == "high" for body in transport.bodies))

    def test_finish_reply_is_counted(self):
        result, _ = self.run_script(self.toolkit(), [reply(("finish", {"status": "failure", "summary": "done"}))])
        self.assertEqual(result["successful_model_replies"], 1)
        self.assertEqual(result["finish_calls_executed"], 1)
        self.assertEqual(result["env_steps"], 0)

    def test_text_only_reply_is_counted_and_does_not_inject_python_nudge(self):
        result, transport = self.run_script(self.toolkit(), [reply(text="cannot solve")], budget=3)
        self.assertEqual(result["successful_model_replies"], 1)
        self.assertEqual(len(transport.bodies), 1)
        messages = json.loads((self.root / "run" / "messages.json").read_text())
        self.assertEqual([message["role"] for message in messages], ["user", "assistant"])

    def test_interface_cap_is_distinct_from_reply_cap(self):
        toolkit = self.toolkit(cap=1)
        result, _ = self.run_script(toolkit, [reply(("move", {}), ("move", {})),
            reply(("finish", {"status": "failure", "summary": "decision budget"}))], budget=3, cap=1)
        self.assertTrue(toolkit.turn_budget_exhausted)
        self.assertEqual(result["successful_model_replies"], 2)
        self.assertEqual(result["env_steps"], 1)

    def test_schema_and_dispatch_expose_only_documented_public_members(self):
        toolkit = self.toolkit()
        names = {spec["name"] for spec in toolkit.get_tools_spec()}
        self.assertEqual(names, {"move", "state", "get_position", "finish"})
        before = toolkit.robo._backend.env_steps()
        denied = toolkit.execute_tool("_backend", {})
        self.assertIn("error", denied.result)
        self.assertEqual(toolkit.robo._backend.env_steps(), before)
        invalid = toolkit.execute_tool("move", {"unexpected": 3})
        self.assertIn("exception", invalid.result)
        self.assertEqual(toolkit.robo._backend.env_steps(), before)

    def test_single_primitive_feedback_matches_native_trailing_expression(self):
        tools, cells = self.toolkit(label="tools"), self.toolkit(interface="cells", label="cells")
        direct = tools.execute_tool("move", {"delta": 4}).result
        programmatic = cells.execute_tool("python", {"code": "robo.move(4)"}).result
        for key in ("value", "state", "moved", "env_steps", "primitive_calls"):
            self.assertEqual(direct[key], programmatic[key])

    def test_both_real_surrol_robot_classes_have_complete_reviewable_tool_schemas(self):
        from repro.code_as_action.surrol_adapter import SurrolRobot
        from repro.code_as_action.surrol_ecm_adapter import EcmRobot
        for cls in (SurrolRobot, EcmRobot):
            toolkit = PrimitiveToolkit(cls(FakeBackend()), workspace=self.root / cls.__name__)
            specs = toolkit.get_tools_spec()
            json.dumps(specs)
            names = {spec["name"] for spec in specs}
            self.assertIn("state", names)
            self.assertIn("move_to", names)
            self.assertNotIn("python", names)
            self.assertNotIn("run_program", names)
            self.assertNotIn("reset", names)
            if cls is SurrolRobot:
                self.assertTrue({"move_to_both", "set_gripper", "home"} <= names)
                self.assertNotIn("image", names)
            else:
                self.assertTrue({"roll_to", "roll_by", "look", "image", "cvc", "track"} <= names)

    def test_model_response_deadline_stops_both_interfaces(self):
        for interface in ("cells", "primitive_tools"):
            toolkit = self.toolkit(interface=interface, label=interface)
            def timeout_transport(url, body, timeout_s):
                time.sleep(timeout_s + .005)
                return 408, {"error": "request expired"}
            result = run_paired_runtime(
                toolkit, "Shared task", [], interface=interface, transport=timeout_transport,
                out_dir=self.root / (interface + "_timeout"), model_reply_budget=2,
                budget_s=.015, retries=0,
            )
            self.assertEqual(result["generation_status"], "timeout")
            self.assertEqual(result["successful_model_replies"], 0)
            self.assertEqual(result["env_steps"], 0)
            self.assertTrue(toolkit.robo._backend.cancelled)

    def test_prompts_have_byte_identical_api_knowledge_and_task_context(self):
        from pyrualean.prompt import TaskCard
        from pyrualean.robots import get_adapter
        card = TaskCard(suite="surrol", task="NeedleReach", seed=0,
                        task_language="reach", object_names=["needle"], max_env_steps=50, robot="surrol")
        prompts, digest = paired_prompts(card, get_adapter("surrol"), budget_s=600,
                                         model_reply_budget=40, max_decisions=None,
                                         feedback="rich", images="none")
        common = [prompt[prompt.index("# API reference"):] for prompt in prompts.values()]
        self.assertEqual(common[0], common[1])
        self.assertEqual(len(digest), 64)

    def test_active_track_has_identical_correct_scoring_and_no_false_horizon_failure(self):
        from pyrualean.prompt import TaskCard
        from pyrualean.robots import get_adapter
        card = TaskCard(suite="surrol_ecm", task="ActiveTrack", seed=0,
                        task_language="track", object_names=["cube"], max_env_steps=500, robot="surrol_ecm")
        prompts, _ = paired_prompts(card, get_adapter("surrol_ecm"), budget_s=600,
                                    model_reply_budget=40, max_decisions=None, feedback="rich", images="none")
        sections = [prompt[prompt.index("# Shared task scoring"):] for prompt in prompts.values()]
        self.assertEqual(sections[0], sections[1])
        for prompt in prompts.values():
            self.assertIn("Reaching the 500-step horizon while the target remains in view is a pass", prompt)
            self.assertNotIn("that counts as a failure", prompt)
            self.assertNotIn("Camera images are never attached", prompt)
            self.assertIn("images=none is not a strict no-image ablation", prompt)
            self.assertNotIn("The task is not reproducible", prompt)
            self.assertNotIn("NO image you can look at", prompt)
            self.assertIn("This paired experiment fixes the target trajectory", prompt)
            self.assertIn("tracking\n    tasks also provide pixels through image/show", prompt)

    def test_schema_does_not_repeat_the_shared_full_method_documentation(self):
        from repro.code_as_action.surrol_adapter import SurrolRobot
        toolkit = PrimitiveToolkit(SurrolRobot(FakeBackend()), workspace=self.root / "schema")
        move = next(spec for spec in toolkit.get_tools_spec() if spec["name"] == "move_to")
        self.assertEqual(move["description"], "Call the documented robo.move_to method.")
        self.assertNotIn("proportional servo", json.dumps(toolkit.get_tools_spec()))

    def test_image_artifact_show_and_motion_match_for_every_attachment_policy(self):
        from PIL import Image
        scenarios = [
            ("image", {"camera": "synthetic"}, "display(robo.image('synthetic'))", lambda policy: 1),
            ("artifact", {"name": "synthetic.png"}, "display(robo.artifact('synthetic.png'))", lambda policy: 1),
            ("show", {"camera": "synthetic"}, "robo.show('synthetic')", lambda policy: int(policy == "on-demand")),
            ("move", {}, "robo.move()", lambda policy: int(policy == "on-motion")),
        ]
        for policy in ("none", "on-demand", "on-motion"):
            for name, arguments, code, expected in scenarios:
                with self.subTest(policy=policy, primitive=name):
                    root = self.root / policy / name
                    tools = PrimitiveToolkit(ImageRobot(), workspace=root / "tools", images=policy)
                    cells = ArmToolkit(ImageRobot(), arm="cells", workspace=root / "cells", images=policy)
                    direct = tools.execute_tool(name, arguments)
                    cell = cells.execute_tool("python", {"code": code})
                    self.assertEqual(len(direct.images), expected(policy))
                    self.assertEqual(len(cell.images), expected(policy))
                    self.assertEqual([hashlib.sha256(data).hexdigest() for data in direct.images],
                                     [hashlib.sha256(data).hexdigest() for data in cell.images])
                    for data in direct.images + cell.images:
                        Image.open(io.BytesIO(data)).verify()

    def test_real_ecm_image_method_displays_identical_synthetic_camera_pixels(self):
        from repro.code_as_action.surrol_ecm_adapter import EcmRobot
        class CameraBackend(FakeBackend):
            def artifact(self, name, step=-1):
                return ImageRobot().artifact(name, step=step)
        for policy in ("none", "on-demand", "on-motion"):
            tools = PrimitiveToolkit(EcmRobot(CameraBackend()), workspace=self.root / policy / "ecm-tools", images=policy)
            cells = ArmToolkit(EcmRobot(CameraBackend()), arm="cells", workspace=self.root / policy / "ecm-cells", images=policy)
            direct = tools.execute_tool("image", {"camera": "endoscope"})
            cell = cells.execute_tool("python", {"code": "display(robo.image('endoscope'))"})
            self.assertEqual(len(direct.images), 1)
            self.assertEqual(direct.images, cell.images)


if __name__ == "__main__":
    unittest.main()
