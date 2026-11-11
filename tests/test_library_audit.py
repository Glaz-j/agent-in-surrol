import unittest
from unittest.mock import patch
from scripts.report_library_runtime import validate_helper_invocation
from repro.library_contract_runtime.transport import LibraryTransport, static_contract
import json


class LibraryAuditTest(unittest.TestCase):
    def test_contract_control_changes_only_prompt_information(self):
        body={"messages":[{"role":"user","content":"original task"}], "other":3}
        seen=[]
        def original(self, actual, ctx, timeout):
            seen.append((actual,ctx,timeout))
            return "helper"
        with patch("repro.library_runtime.transport.LibraryTransport.fresh_code",original):
            result=LibraryTransport.fresh_code(LibraryTransport.__new__(LibraryTransport),body,{"budget":6},7)
        self.assertEqual(result,"helper")
        self.assertEqual(len(body["messages"]),1)
        actual,ctx,timeout=seen[0]
        self.assertEqual(actual["messages"][0],body["messages"][0])
        self.assertEqual(json.loads(actual["messages"][1]["content"].split('\n',1)[1]),static_contract())
        self.assertEqual((actual["other"],ctx,timeout),(3,{"budget":6},7))

    def test_tuple_public_state_survives_json_archival(self):
        definition="def recover(ctx):\n    pass"
        validate_helper_invocation(definition+"\nrecover({'xyz': (1., 2., 3.)})", definition, {"xyz":[1.,2.,3.]})
        with self.assertRaises(ValueError):
            validate_helper_invocation(definition+"\nrecover({'xyz': (1., 2., 4.)})", definition, {"xyz":[1.,2.,3.]})
        with self.assertRaises(ValueError):
            validate_helper_invocation(definition+"\nrecover({})\nrobo.move_to([0,0,0])", definition, {})


if __name__ == "__main__":
    unittest.main()
