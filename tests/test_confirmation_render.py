import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.render_confirmation_report import cost, interval, validate, markdown
from scripts.compare_confirmation import compare, ROOT
from tests.test_confirmation_comparison import row


class ConfirmationRender(unittest.TestCase):
    def test_unknown_costs_and_unestimable_intervals(self):
        self.assertIn("unknown in 2 episodes",cost({"reported_sum":100,"unknown_episodes":2}))
        self.assertEqual(interval({"estimate":None}),"not estimable")
        self.assertEqual(interval({"estimate":-.1,"ci95":[-.2,0]},100),"-10.00 [-20.00, +0.00]")

    def test_partial_comparison_rejected(self):
        with self.assertRaisesRegex(ValueError,"complete confirmation"):
            validate({"schema":"independent-confirmation-comparison-v1","complete":False})

    def test_full_report_includes_strong_control_and_charges_native_once(self):
        import repro.code_as_action
        from repro.confirmation.protocol import selections
        rows=[]
        for source,task,seed,condition,policy,group in selections("confirmation"):
            r=row(task,seed,policy)
            r.update(source=source,condition=condition,analysis_group=group,plan_replacements=0)
            r["id"]=f"{task}_{source}_{seed}_{condition}_{policy}"
            r["total_tokens"]=100 if policy=="online" else 0
            rows.append(r)
        ledger={"inventory_valid":True,"all_declared_cases_terminal":True,
                "known_total_tokens_including_source_construction":1000,"provider_summary":{}}
        with patch("scripts.compare_confirmation.load_verified",return_value=(rows,{"sha256":"fixture"},ROOT/"fixture-freeze.json")), \
             patch("scripts.compare_confirmation.read",return_value=ledger), \
             patch("scripts.compare_confirmation.sha",return_value="fixture"):
            report=compare(ROOT/"fixture-audit.json",ROOT/"runs/fixture")
        with patch("scripts.render_confirmation_report.sha",return_value="fixture"):
            validate(report)
            rendered=markdown(report,ROOT/"fixture.json")
            self.assertIn("| total_tokens | 13,600 |",rendered)
            self.assertIn("| source0/normal/psm | Speed + flags | 60 |",rendered)
            self.assertIn("| source2/stress/psm | Speed + flags | 36 |",rendered)
            altered=copy.deepcopy(report)
            altered["unique_native_episodes"]=272
            with self.assertRaisesRegex(ValueError,"exactly once"):
                validate(altered)
            altered=copy.deepcopy(report)
            altered["groups"]["source0/normal"]["n_scenes"]=99
            with self.assertRaisesRegex(ValueError,"incomplete source"):
                validate(altered)
        from paper.prepare_confirmation import tables
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            tables(report,out)
            self.assertEqual(len((out/"success_rows.tex").read_text().splitlines()),6)
            self.assertEqual(len((out/"contrast_rows.tex").read_text().splitlines()),24)
            self.assertEqual(len((out/"task_rows.tex").read_text().splitlines()),39)
            self.assertEqual(len((out/"motion_rows.tex").read_text().splitlines()),24)
            self.assertEqual(len((out/"native_rows.tex").read_text().splitlines()),6)
            self.assertEqual(len((out/"scheduling_rows.tex").read_text().splitlines()),5)
            self.assertEqual(len((out/"timing_rows.tex").read_text().splitlines()),11)
            for source in (0,1,2):
                self.assertEqual(len((out/f"task_rows_s{source}.tex").read_text().splitlines()),13)
            self.assertIn("13,600",(out/"cost_rows.tex").read_text())
            self.assertIn("ConfirmNativeTokens}{10,000}",(out/"numbers.tex").read_text())


if __name__=="__main__":
    unittest.main()
