import unittest
from scripts.describe_confirmation_failures import observations


class FailureEvidence(unittest.TestCase):
    def test_reached_targets_do_not_imply_success_or_intervention(self):
        result={"success":False,"status":"completed","protocol_error":None,"env_steps":30,
                "accounting":{"local_retries":0,"model_calls":0}}
        states=[{"steps_left":20,"holding":False,"goal_dist":.25,"world_scale":5,"truncated":False}]
        events=[{"name":"move_to","returned":{"log":{"result":{"reached":True}}},"after":[{"step":30,"holding":False}]}]
        decisions=[{"step":30,"action":"cached","assessment":{"alarm":True,"reason":"lift_without_object"}}]
        r=observations(result,states,events,decisions)
        self.assertFalse(r["backend_success"])
        self.assertTrue(r["all_reported_motion_targets_reached"])
        self.assertEqual(r["final_goal_distance_m"],[.05])
        self.assertEqual(len(r["alarms_without_retry_or_model"]),1)
        events[0]["returned"]={}
        self.assertFalse(observations(result,states,events,decisions)["all_reported_motion_targets_reached"])

    def test_valid_replacements_and_clean_runtime_can_still_fail_early(self):
        result={"success":False,"status":"completed","protocol_error":None,"env_steps":27,
                "accounting":{"local_retries":0,"model_calls":2}}
        states=[{"steps_left":23,"holding":False,"truncated":False}]
        decisions=[{"decision_index":4,"step":11,"action":"model","model_decision":"replace",
                    "plan_revision":0,"dispatched_revision":1,
                    "assessment":{"alarm":True,"reason":"unreached","phase":"approach"}},
                   {"action":"model","assessment":{"alarm":False,"reason":"native_request_passthrough"}}]
        turns=[{"index":0,"tool":"python","ok":True,"env_steps":27},
               {"index":1,"tool":"finish","ok":True,"env_steps":0}]
        r=observations(result,states,[],decisions,turns)
        self.assertFalse(r["backend_success"])
        self.assertEqual(r["remaining_physical_steps"],[23])
        self.assertEqual(r["interventions"][0]["plan_revision_dispatched"],1)
        self.assertEqual(r["interventions"][0]["step"],11)
        self.assertIsNone(r["interventions"][1]["step"])
        self.assertTrue(r["tool_execution"]["all_turns_reported_ok"])
        turns[0]["ok"]=False
        del turns[1]["ok"]
        execution=observations(result,states,[],decisions,turns)["tool_execution"]
        self.assertFalse(execution["all_turns_reported_ok"])
        self.assertEqual(execution["unknown_status_count"],1)
        self.assertEqual(execution["reported_failed_turns"][0]["index"],0)


if __name__=="__main__":
    unittest.main()
