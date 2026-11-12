import unittest
from scripts.compare_effect_sources import gate


def fixture():
    return {s:[{'task':'Task','seed':0,'policy':p,'success':True,'env_steps':10}
               for p in ('recover','fusion','effect_fast')] for s in (0,1,2)}


class SourceGateTests(unittest.TestCase):
    def test_equal_outcomes_do_not_establish_incremental_value(self):
        self.assertFalse(gate(fixture())['pass'])
    def test_gain_with_no_regressions_passes_exploratory_gate(self):
        rows=fixture();rows[1][1]['success']=False
        self.assertTrue(gate(rows)['pass'])
    def test_one_source_gain_cannot_hide_another_source_regression(self):
        rows=fixture();rows[1][1]['success']=False;rows[2][2]['success']=False
        self.assertFalse(gate(rows)['pass'])
    def test_shared_success_motion_cost_can_block_promotion(self):
        rows=fixture();rows[1][1]['success']=False;rows[0][2]['env_steps']=11
        self.assertFalse(gate(rows)['pass'])
    def test_missing_source_or_unmatched_scene_is_not_a_valid_gate(self):
        rows=fixture();rows.pop(2)
        with self.assertRaises(ValueError):gate(rows)
        rows=fixture();rows[1][2]['seed']=1
        with self.assertRaises(ValueError):gate(rows)


if __name__=='__main__':
    unittest.main()
