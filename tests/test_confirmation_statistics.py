import unittest
from scripts.confirmation_statistics import exact_discordance, holm, paired_bootstrap


class StatisticsTest(unittest.TestCase):
    def test_exact_discordance_counts_all_losses(self):
        self.assertEqual(exact_discordance(0,0),1.)
        self.assertEqual(exact_discordance(5,0),.0625)
        self.assertEqual(exact_discordance(0,5),.0625)
        self.assertEqual(exact_discordance(3,3),1.)

    def test_holm_restores_original_contrast_order(self):
        result=holm([.2,.01,.04,.02])
        for actual,expected in zip(result,[.2,.04,.08,.06]):
            self.assertAlmostEqual(actual,expected)

    def test_bootstrap_uses_equal_tasks_and_preserves_pairing(self):
        # Task A has ten pairs and task B one. Equal-task effect is zero, not 9/11.
        result=paired_bootstrap({"A":[(0,1)]*10,"B":[(1,0)]},replicates=100)
        self.assertEqual(result["estimate"],0.)
        self.assertEqual(result["ci95"],[0.,0.])
        self.assertEqual(result["pairs"],11)
        same=paired_bootstrap({"A":[(10,10),(30,30)]},replicates=100)
        self.assertEqual(same["ci95"],[0.,0.])


if __name__ == "__main__":
    unittest.main()
