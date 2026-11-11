import json
import unittest

from repro.adaptive.blocks import response
from repro.guarded.blocks import segment
from repro.guarded.monitor import assess, upcoming_close


class GuardedRuntime(unittest.TestCase):
    def test_conditional_close_not_assumed(self):
        self.assertEqual(upcoming_close(response("print(robo.set_gripper(True, arm=1, steps=3))","x")),1)
        self.assertIsNone(upcoming_close(response("if ready:\n    robo.set_gripper(True, arm=1)","x")))
        self.assertIsNone(upcoming_close(response("robo.set_gripper(False, arm=1)","x")))

    def test_grasp_precondition_overrides_progressing_approach(self):
        state={"success":False,"truncated":False,"world_scale":1,"holding":False,
               "tip_pos":[0,0,.05],"grasp_point":[0,0,0]}
        event={"name":"move_to","arguments":{"arm":0,"gripper":1},"before":[state],
               "returned":{"log":{"result":{"reached":False,"target_xyz":[0,0,0],"start_xyz":[0,0,.1],"final_dist":.05}}}}
        self.assertFalse(assess([event],[state],progress=True)["alarm"])
        result=assess([event],[state],progress=True,next_response=response("robo.set_gripper(True)","x"))
        self.assertTrue(result["alarm"])
        self.assertEqual(result["reason"],"close_requires_completed_approach")
        state["success"]=True
        self.assertFalse(assess([event],[state],progress=True,next_response=response("robo.set_gripper(True)","x"))["alarm"])

    def test_contact_boundaries_preserve_statement_order(self):
        code="x=1\nrobo.move_to([0,0,1],1)\nrobo.set_gripper(True)\nrobo.move_to([0,0,2],-1)\nx+=1"
        blocks,_=segment([response(code,"x")],"guarded")
        codes=[json.loads(b["tool_calls"][0]["function"]["arguments"])["code"] for b in blocks]
        self.assertEqual(len(codes),4)
        self.assertIn("move_to",codes[0])
        self.assertNotIn("set_gripper",codes[0])
        self.assertIn("set_gripper",codes[1])
        import ast
        self.assertEqual(ast.dump(ast.parse("\n".join(codes))),ast.dump(ast.parse(code)))


if __name__=="__main__":
    unittest.main()
