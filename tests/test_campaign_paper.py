import unittest
from paper.prepare_campaign import equivalent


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


if __name__=="__main__":
    unittest.main()
