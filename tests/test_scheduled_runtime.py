import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import unittest

import repro.code_as_action
from repro.adaptive.blocks import response
from repro.scheduled.transport import ScheduledTransport


STATE={"world_scale":5.,"step":5,"steps_left":45,"success":False,"truncated":False,"holding":False,
       "tip_pos":[0,0,.2],"grasp_point":[0,0,0]}


def motion():
    return {"name":"move_to","arguments":{"arm":0,"gripper":1},"before":[dict(STATE)],
            "returned":{"log":{"result":{"reached":True}}}}


def reply(decision="continue",cells=None):
    return json.dumps({"model":"gpt-6-astra","usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15},
        "choices":[{"message":{"role":"assistant","tool_calls":[{"id":"proposal","type":"function", "function":{
            "name":"manage_program","arguments":json.dumps({"decision":decision,"reason":"test","cells":cells or []})}}]}}]}).encode()


class ScheduledRuntime(unittest.TestCase):
    def make(self,root,provider,budget=2):
        trace=SimpleNamespace(primitives=[])
        robot=SimpleNamespace(n_arms=1,state=lambda arm:dict(STATE))
        source=[response("print('old')",f"old{i}") for i in range(12)]
        transport=ScheduledTransport(source,robot,trace,method="periodic",out=Path(root)/"a",task="PegTransfer",
            bundle_sha="a"*64,source_parent="b"*64,max_model_calls=budget,provider=provider)
        return transport,trace

    @patch("repro.scheduled.transport.asdict",lambda state:state)
    def test_periodic_consults_repeatedly_and_continues_after_budget(self):
        calls=[]
        def provider(raw,timeout):
            calls.append(json.loads(raw))
            return 200,[],reply()
        with tempfile.TemporaryDirectory() as root:
            transport,trace=self.make(root,provider)
            transport("",{"messages":[]},1)
            for _ in range(5):
                trace.primitives.extend([motion(),motion()])
                transport("",{"messages":[]},1)
            self.assertEqual(len(calls),2)
            self.assertEqual(transport.dispatches,6)
            self.assertFalse(transport.stopped())
            self.assertEqual(transport.accounting()["total_tokens"],30)
            self.assertEqual([r["cached_motion_count"] for r in transport.records if r["action"]=="model"],[2,4])

    @patch("repro.scheduled.transport.asdict",lambda state:state)
    def test_replacement_discards_old_tail_and_preserves_lineage(self):
        def provider(raw,timeout):
            return 200,[],reply("replace",[{"title":"new","code":"print('replacement')"}])
        with tempfile.TemporaryDirectory() as root:
            transport,trace=self.make(root,provider)
            previous=transport.plan_sha
            transport("",{"messages":[]},1)
            trace.primitives.extend([motion(),motion()])
            _,payload=transport("",{"messages":[]},1)
            code=json.loads(payload["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"])["code"]
            self.assertIn("replacement",code)
            self.assertNotIn("old",code)
            self.assertEqual(transport.replans,1)
            record=json.loads((Path(root)/"a/model_01/proposal.json").read_text())
            self.assertEqual(record["previous_plan_sha256"],previous)
            self.assertEqual(record["next_plan_sha256"],transport.plan_sha)

    @patch("repro.scheduled.transport.asdict",lambda state:state)
    def test_invalid_proposal_consumes_attempt_and_is_not_retried(self):
        def provider(raw,timeout):
            return 200,[],reply("replace",[{"title":"invalid","code":"import os"}])
        with tempfile.TemporaryDirectory() as root:
            transport,trace=self.make(root,provider)
            transport("",{"messages":[]},1)
            trace.primitives.extend([motion(),motion()])
            _,payload=transport("",{"messages":[]},1)
            self.assertTrue(transport.stopped())
            self.assertEqual(transport.model_calls,1)
            self.assertEqual(transport.accounting()["total_tokens"],15)
            self.assertFalse(transport.failed)
            self.assertEqual(payload["choices"][0]["message"]["tool_calls"][0]["function"]["name"],"finish")


if __name__=="__main__":
    unittest.main()
