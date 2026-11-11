import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import repro.code_as_action
from repro.confirmation.program import configuration
from repro.confirmation.protocol import selections
from repro.confirmation.transport import ScheduledTransport
from repro.confirmation.transport import CONTRACT_MARKER
from repro.library_contract_runtime.transport import static_contract
from repro.adaptive.blocks import response
from repro.deployment.program import configuration as original_configuration
from tests.test_scheduled_runtime import reply
from scripts.run_confirmation_matrix import terminal_outcome


class ConfirmationTest(unittest.TestCase):
    def test_native_malformed_is_a_retained_outcome_but_provider_fault_is_not(self):
        process={"exit_code":2,"timed_out":False}
        result={"error":None,"status":"malformed","accounting":{"provider_failed":False}}
        self.assertTrue(terminal_outcome({"policy":"online"},process,result))
        self.assertFalse(terminal_outcome({"policy":"fusion"},process,result))
        result["accounting"]["provider_failed"]=True
        self.assertFalse(terminal_outcome({"policy":"online"},process,result))
        result["accounting"]["provider_failed"]=False
        process["timed_out"]=True
        self.assertFalse(terminal_outcome({"policy":"online"},process,result))

    def test_replacement_controls_receive_the_explicit_checker_contract(self):
        sent=[]
        def provider(raw,timeout):
            sent.append(json.loads(raw))
            return 200,[],reply()
        with tempfile.TemporaryDirectory() as root:
            t=ScheduledTransport([response("print('tail')","tail")],SimpleNamespace(),SimpleNamespace(primitives=[]),
                method="periodic",out=Path(root)/"a",task="NeedlePick",bundle_sha="a"*64,source_parent="b"*64,
                max_model_calls=2,provider=provider)
            self.assertEqual(t._consult({"messages":[]},[],[],1),"continue")
            messages=sent[0]["messages"]
            self.assertEqual(json.loads(messages[0]["content"][len(CONTRACT_MARKER):]),static_contract())
            self.assertEqual(t.accounting()["model_calls"],1)

    def test_selected_offline_arms_are_exactly_the_screened_configuration(self):
        for task in ("NeedlePick","BiPegTransfer","ECMReach","ActiveTrack"):
            for policy in ("p0","speed","recover","fusion","simple"):
                self.assertEqual(configuration(task,policy),original_configuration(task,policy))
            self.assertEqual(configuration(task,"online")["model_call_cap"],40)

    def test_frozen_matrix_has_full_primary_benchmark_and_no_duplicate_attempts(self):
        cases=selections("confirmation")
        self.assertEqual(len(cases),1584)
        self.assertEqual(len({c[:5] for c in cases}),1584)
        self.assertEqual(sum(c[0]==0 and c[4]=="fusion" and c[5]=="normal" for c in cases),100)
        self.assertEqual(sum(c[4]=="online" for c in cases),136)
        self.assertEqual(sum(c[5]=="scheduling" for c in cases),108)
        self.assertEqual({c[2] for c in cases},set(range(1000,1010)))
        self.assertEqual(len(selections("parity")),30)
        self.assertTrue({c[2] for c in selections("parity")}.isdisjoint({c[2] for c in cases}))

    def test_native_transport_passes_request_unchanged_without_state_queries(self):
        sent=[]
        body={"messages":[{"role":"user","content":"native prompt"}],"tools":[{"type":"function"}],"model":"gpt-6-astra"}
        original=copy.deepcopy(body)
        def provider(raw,timeout):
            sent.append(json.loads(raw))
            return 200,[],reply()
        with tempfile.TemporaryDirectory() as root:
            robot=SimpleNamespace(state=lambda *a:self.fail("native transport must not add observations"))
            transport=ScheduledTransport([],robot,SimpleNamespace(primitives=[]),method="online",out=Path(root)/"a",
                task="NeedlePick",bundle_sha="a"*64,source_parent="b"*64,max_model_calls=1,provider=provider)
            transport("",body,1)
            self.assertEqual(sent,[original])
            self.assertEqual(body,original)
            self.assertTrue(transport.stopped())
            with self.assertRaises(RuntimeError):
                transport("",body,1)
            self.assertEqual(transport.accounting()["model_calls"],1)


if __name__ == "__main__":
    unittest.main()
