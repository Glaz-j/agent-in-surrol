import unittest
from unittest.mock import patch
from scripts.compare_confirmation import summarize, totals, compare, time_distributions, ROOT, ARMS, COST_FIELDS, TIME_FIELDS


def row(task, seed, arm, success=True, steps=10):
    return {**dict.fromkeys(COST_FIELDS,0),"source":0,"task":task,"seed":seed,"condition":"clean",
            "policy":arm,"success":success,"valid_success":success,"env_steps":steps,
            "id":f"{task}_{seed}_{arm}","runtime_status":"completed","protocol_error":None,"tracking_quality":None}


class ConfirmationComparison(unittest.TestCase):
    def test_failures_do_not_appear_as_efficiency_gains(self):
        rows=[row("NeedlePick",s,a,success=not(s==1 and a=="fusion"),steps=1 if s==1 and a=="fusion" else 10)
              for s in (0,1) for a in ARMS]
        report=summarize(rows,primary_family=True)
        contrast=report["predeclared_four_contrasts"][0]
        self.assertEqual(contrast["n"],2)
        self.assertEqual(len(contrast["candidate_regressions"]),1)
        self.assertEqual(contrast["common_success_n"],1)
        self.assertEqual(contrast["common_success_task_macro_relative_step_reduction"],0)
        self.assertEqual(report["arms"]["fusion"]["all_attempt_costs"]["env_steps"]["reported_sum"],11)
        self.assertEqual(contrast["holm_four_contrasts_p"],1)

    def test_task_macro_and_source_separation(self):
        rows=[row("NeedlePick",s,a,success=(a=="fusion")) for s in range(3) for a in ARMS]
        rows += [row("PegTransfer",0,a,success=False) for a in ARMS]
        report=summarize(rows,primary_family=True)
        self.assertEqual(report["arms"]["fusion"]["task_macro_success"],.5)
        self.assertEqual(report["predeclared_four_contrasts"][0]["paired_success_delta"],.75)
        self.assertEqual(report["predeclared_four_contrasts"][0]["success_task_macro_paired_bootstrap"]["estimate"],.5)
        with self.assertRaisesRegex(ValueError,"source cohorts"):
            summarize(rows+[{**rows[0],"source":1}])

    def test_missing_and_duplicate_arms_rejected(self):
        rows=[row("NeedlePick",0,a) for a in ARMS]
        with self.assertRaisesRegex(ValueError,"incomplete"):
            summarize(rows[:-1])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            summarize(rows+[rows[0]])

    def test_unknown_usage_is_not_zero(self):
        report=totals([{"total_tokens":10},{"total_tokens":None}],("total_tokens",))
        self.assertEqual(report["total_tokens"],{"reported_sum":10,"unknown_episodes":1})

    def test_timing_retains_failed_attempts_and_missingness(self):
        rows=[{**dict.fromkeys(TIME_FIELDS,t),"valid_success":ok} for t,ok in ((1,False),(9,True),(None,False))]
        times=time_distributions(rows)
        self.assertEqual(times['process_wall_s']['median'],5)
        self.assertEqual(times['process_wall_s']['known_episodes'],2)
        self.assertEqual(times['process_wall_s']['unknown_episodes'],1)
        self.assertAlmostEqual(times['process_wall_s']['p90'],8.2)
        self.assertIsNone(time_distributions([{f:None for f in TIME_FIELDS}])['model_wait_s']['median'])
        rows[0]['model_wait_s']=-1
        with self.assertRaisesRegex(ValueError,'duration'):
            time_distributions(rows)

    def test_full_declared_matrix_grouping_and_native_cost_once(self):
        import repro.code_as_action
        from repro.confirmation.protocol import selections
        rows=[]
        for source,task,seed,condition,policy,group in selections("confirmation"):
            item=row(task,seed,policy)
            item.update(source=source,condition=condition,analysis_group=group)
            item["id"]=f"{task}_{source}_{seed}_{condition}_{policy}"
            item["total_tokens"]=100 if policy=="online" else 0
            rows.append(item)
        ledger={"inventory_valid":True,"all_declared_cases_terminal":True,
                "known_total_tokens_including_source_construction":1000,"provider_summary":{}}
        with patch("scripts.compare_confirmation.load_verified",return_value=(rows,{"sha256":"synthetic"},ROOT/"fake-freeze.json")), \
             patch("scripts.compare_confirmation.read",return_value=ledger), \
             patch("scripts.compare_confirmation.sha",return_value="synthetic"):
            report=compare(ROOT/"fake-audit.json",ROOT/"runs/fake")
        self.assertEqual(report["unique_episodes"],1584)
        self.assertEqual(report["unique_native_episodes"],136)
        self.assertEqual(report["unique_all_attempt_costs"]["total_tokens"]["reported_sum"],13600)
        self.assertTrue(report["complete_clean_matrix"])
        self.assertTrue(report["screening_cost_amortization"]["break_even_identified"])
        self.assertEqual(report["groups"]["source0/normal"]["n_scenes"],100)
        self.assertEqual(report["groups"]["source1/normal"]["n_scenes"],30)
        self.assertEqual(report["groups"]["source2/stress"]["n_scenes"],36)
        self.assertEqual(report["native_reference_comparisons_exploratory"]["source1/normal"]["n_scenes"],30)
        self.assertEqual(report["scheduling_comparison_exploratory"]["n_scenes"],36)
        self.assertTrue(all(len(g["predeclared_four_contrasts"])==4 for g in report["groups"].values()))

        # Missing usage in the screening numerator makes the known-usage ratio
        # an illustration, not a proved amortization bound.
        ledger["provider_summary"]={"runtime":{"tokens":{"total_tokens":{"unknown_records":1}}}}
        with patch("scripts.compare_confirmation.load_verified",return_value=(rows,{"sha256":"synthetic"},ROOT/"fake-freeze.json")), \
             patch("scripts.compare_confirmation.read",return_value=ledger), \
             patch("scripts.compare_confirmation.sha",return_value="synthetic"):
            uncertain=compare(ROOT/"fake-audit.json",ROOT/"runs/fake")
        self.assertFalse(uncertain["screening_cost_amortization"]["break_even_identified"])
        self.assertEqual(uncertain["screening_cost_amortization"]["known_usage_deployments_equivalent"],10)


if __name__=="__main__":
    unittest.main()
