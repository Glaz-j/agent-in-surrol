import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import repro.code_as_action
from repro.adaptive.blocks import response
from repro.deployment.program import parameterize, configuration, ECM_TASKS
from repro.deployment.transport import ScheduledTransport
from tests.test_scheduled_runtime import STATE, reply, motion


class DeploymentRuntime(unittest.TestCase):
    def test_parameter_changes_preserve_noncode_messages_and_input(self):
        original = [{"role":"assistant", "content":"analysis"}, response("robo.move_to([0,0,1])", "move"),
                    {"role":"assistant", "tool_calls":[{"id":"end", "function":{"name":"finish", "arguments":"{}"}}]}]
        saved = copy.deepcopy(original)
        actual, changes = parameterize(original, "NeedlePick", 1.3)
        self.assertEqual(original, saved)
        self.assertEqual(actual[0], original[0])
        self.assertEqual(actual[-1], original[-1])
        self.assertEqual(changes, 1)
        code = json.loads(actual[1]["tool_calls"][0]["function"]["arguments"])["code"]
        self.assertIn("min(0.01 * robo.world_scale, 0.004 * robo.world_scale * 1.3)", code)

    def test_ecm_programs_and_active_track_horizon_are_not_accelerated(self):
        program = [response("print(robo.track(max_steps=500))", "track")]
        for task in ECM_TASKS:
            self.assertEqual(parameterize(program, task, 1.3), (program, 0))
            self.assertEqual(configuration(task,"fusion")["method"], "fixed")
            self.assertEqual(configuration(task,"hybrid")["model_call_cap"], 0)
            self.assertEqual(configuration(task,"online")["method"], "online")

    @patch("repro.deployment.transport.asdict", lambda value:value)
    def test_simple_local_flags_can_retry_without_a_provider(self):
        with tempfile.TemporaryDirectory() as root:
            event = motion()
            event["returned"]["log"]["result"] = {"reached":False,"final_dist":.005,"start_xyz":[0,0,.2],"target_xyz":[0,0,.22]}
            trace = SimpleNamespace(primitives=[event])
            robo = SimpleNamespace(n_arms=1,state=lambda arm:dict(STATE))
            transport = ScheduledTransport([response("print('continue')","cached")],robo,trace,
                method="local_flags",out=Path(root)/"a",task="NeedlePick",bundle_sha="a"*64,
                source_parent="b"*64,max_model_calls=0)
            _, payload = transport("",{"messages":[]},1)
            self.assertEqual(transport.local_retries,1)
            self.assertEqual(transport.model_calls,0)
            self.assertIn("robo.move_to",payload["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"])

    @patch("repro.deployment.transport.asdict", lambda value:value)
    def test_ecm_online_uses_ecm_public_state_without_psm_attributes(self):
        calls = []
        def provider(raw,timeout):
            calls.append(json.loads(raw))
            return 200,[],reply()
        with tempfile.TemporaryDirectory() as root:
            robo = SimpleNamespace(state=lambda:{"step":0,"steps_left":500,"success":False,"truncated":False})
            transport = ScheduledTransport([],robo,SimpleNamespace(primitives=[]),method="online",
                out=Path(root)/"a",task="ActiveTrack",bundle_sha="a"*64,source_parent="b"*64,
                max_model_calls=1,provider=provider)
            transport("",{"messages":[]},1)
            self.assertEqual(len(calls),1)
            self.assertTrue(transport.stopped())
            self.assertEqual(transport.accounting()["total_tokens"],15)


if __name__ == "__main__":
    unittest.main()
