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


if __name__=="__main__":
    unittest.main()
