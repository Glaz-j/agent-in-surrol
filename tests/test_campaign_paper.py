import unittest
import copy
from paper.prepare_campaign import equivalent, supplementary_rows, read, BASE


class CampaignPaper(unittest.TestCase):
    def test_cross_platform_rounding_and_paths_only(self):
        left={"n":18,"path":1.23456789012345,"audit":"results\\audit.json","sha256":"abc"}
        right={"n":18,"path":1.23456789012346,"audit":"results/audit.json","sha256":"abc"}
        self.assertTrue(equivalent(left,right))
        for changed in ({**right,"n":19},{**right,"n":18.0},{**right,"path":1.2345},{**right,"sha256":"xyz"}):
            self.assertFalse(equivalent(left,changed))

    def test_missing_rows_and_numeric_types_are_not_equivalent(self):
        self.assertFalse(equivalent([1,2],[1]))
        self.assertFalse(equivalent({"success":True},{"success":1}))
        self.assertFalse(equivalent({"value":1},{"value":1,"extra":0}))

    def test_appendix_keeps_replays_distinct_from_physical_denominators(self):
        names=("block-length-comparison","guarded-paired-final","joint-factorial-paired",
               "allocation-replay","counterfactual-stress-audit")
        reports={n:read(BASE/(n+".json")) for n in names}
        tables=supplementary_rows(reports)
        self.assertEqual({n:len(t.splitlines()) for n,t in tables.items()},
            {"block_rows.tex":9,"guarded_rows.tex":12,"joint_rows.tex":16,
             "allocation_rows.tex":13,"counterfactual_rows.tex":4})
        random_rows=[r for r in tables["allocation_rows.tex"].splitlines() if r.startswith("random &")]
        self.assertEqual(len(random_rows),4)
        for row in random_rows:
            columns=[x.strip() for x in row.removesuffix(r" \\").split(" & ")]
            self.assertEqual(columns[2],"48")
            self.assertEqual(columns[-1],"3")
        changed=copy.deepcopy(reports)
        changed["counterfactual-stress-audit"]["episodes"][0]["success"]=True
        with self.assertRaisesRegex(ValueError,"summary differs"):
            supplementary_rows(changed)
        changed=copy.deepcopy(reports)
        changed["counterfactual-stress-audit"]["total_replayed_prefix_steps"]-=1
        with self.assertRaisesRegex(ValueError,"prefix total"):
            supplementary_rows(changed)


if __name__=="__main__":
    unittest.main()
