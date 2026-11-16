import copy
import unittest

from repro.recovery_suffix_screen.analysis import monitor_evidence, rank_pair, qualify_clean_pairs


class SuffixScreenTests(unittest.TestCase):
    def event(self):
        return {'index':0,'step':12,'repair_steps':3,'check':True,'allowed':True,
            'fired':True,'repaired':True,'continuation':[True,[[3,0,1,None,6,True]]]}

    def test_actual_context_and_unknown_mask_cannot_be_substituted(self):
        event=self.event();sites=[{'descriptor':event['continuation']}]
        self.assertEqual(monitor_evidence([event],sites,False),[event])
        with self.assertRaises(ValueError):monitor_evidence([event],sites,True)
        event=copy.deepcopy(event);event['continuation']=[False,[]]
        self.assertEqual(monitor_evidence([event],sites,True),[event])

    def test_recovery_budget_and_unchecked_invocation_are_rejected(self):
        for key,value in [('repair_steps',15),('check',False),('allowed',False)]:
            event=self.event();sites=[{'descriptor':event['continuation']}];event[key]=value
            with self.assertRaises(ValueError):monitor_evidence([event],sites,False)

    def test_ranking_ignores_short_failed_episode_costs(self):
        def row(success,steps):return dict(valid=True,success=success,steps=steps,queries=1)
        tables={'a':{'x':row(True,12),'y':row(False,1)},'b':{'x':row(True,10),'y':row(False,50)}}
        result=rank_pair(['a','b'],tables)
        self.assertEqual(result['ranked'],['b','a'])
        self.assertEqual(result['joint_success_cases'],['x'])

    def test_invalid_clean_control_preserves_costs_and_actual_fault_outcome(self):
        cases=[{'id':'clean','reference_case':'clean'},{'id':'fault','reference_case':'clean'}]
        table={'clean':dict(supported=True,valid=False,success=False,steps=50,queries=10),
            'fault':dict(supported=True,valid=True,success=True,steps=42,queries=12)}
        records=[{'case':cid,**row,'checks':{},'actual_environment_success':True} for cid,row in table.items()]
        qualify_clean_pairs(cases,table,records)
        self.assertFalse(table['fault']['valid'])
        self.assertFalse(table['fault']['success'])
        self.assertEqual((table['fault']['steps'],table['fault']['queries']),(42,12))
        self.assertTrue(records[1]['actual_environment_success'])
        self.assertFalse(records[1]['checks']['paired_clean_semantic_valid'])


if __name__=='__main__':unittest.main()
