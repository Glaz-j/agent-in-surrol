import unittest
from unittest.mock import patch
from paper.prepare_case_studies import intervals, collect, ROOT


class PhysicalTimeline(unittest.TestCase):
    def event(self,name,start,end):
        return {"name":name,"before":[{"step":start}],"after":[{"step":end}]}

    def test_queries_do_not_add_steps_and_gripper_work_is_retained(self):
        trace=[self.event("get_state",0,0),self.event("move_to",0,7),
               self.event("get_state",7,7),self.event("set_gripper",7,11)]
        result=intervals(trace,11)
        self.assertEqual([s["kind"] for s in result],["motion","gripper"])
        self.assertEqual(sum(s["end"]-s["start"] for s in result),11)

    def test_missing_double_counted_and_incomplete_steps_are_rejected(self):
        for trace,total in [([self.event("move_to",1,7)],7),
                            ([self.event("move_to",0,7),self.event("move_to",6,8)],8),
                            ([self.event("move_to",0,7)],8)]:
            with self.assertRaises(ValueError):
                intervals(trace,total)

    def test_archived_examples_are_paired_but_not_a_complete_matrix(self):
        audit=ROOT/"results/efficiency-recovery-20261112/confirmation-main-checkpoint07-audit.json"
        result=collect(audit)
        self.assertFalse(result["audit_complete_matrix"])
        self.assertEqual([len(c["arms"]) for c in result["cases"]],[5,5,5])
        gauze=result["cases"][0]["arms"][3]["observations"]
        self.assertFalse(gauze["backend_success"])
        self.assertTrue(gauze["tool_execution"]["all_turns_reported_ok"])
        with patch("paper.prepare_case_studies.sha",return_value="changed"):
            with self.assertRaisesRegex(ValueError,"result changed"):
                collect(audit)


if __name__=="__main__":
    unittest.main()
