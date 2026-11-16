"""Integration tests use the real GEPA optimizer but synthetic episode outcomes."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
GEPA = ROOT / "resources/external/gepa/src"
if GEPA.is_dir():
    sys.path.insert(0, str(GEPA))
from repro.online_methods.gepa_adapter import (OnlinePromptAdapter, EvaluationBudgetExhausted,
                                              InfrastructureFailure, attach_policy, objective)


class AdapterTests(unittest.TestCase):
    def cases(self, split="train"):
        return [{"id": f"{split}-{i}", "task": f"task-{i}", "seed": 12345 + i, "split": split} for i in range(2)]

    def execute(self, case, candidate, folder):
        return {"success": True, "model_calls": 2 if candidate["operating_policy"] else 4,
                "provider_failed": False, "public_trace": [{"role": "tool", "content": "public observation"}],
                "private_diagnostic": "must not enter reflection"}

    def test_empty_policy_is_exact_native_and_cannot_replace_prompt(self):
        self.assertEqual(attach_policy("native", {"operating_policy": ""}), "native")
        self.assertTrue(attach_policy("native", {"operating_policy": "guide"}).startswith("native\n"))
        with self.assertRaises(ValueError):
            attach_policy("native", {"system_prompt": "replacement"})

    def test_one_failure_dominates_call_savings_on_ten_cases(self):
        slow = objective({"success": True, "model_calls": 40})
        fast = objective({"success": True, "model_calls": 0})
        self.assertGreater(10 * slow, 9 * fast)
        with self.assertRaises(InfrastructureFailure):
            objective({"success": False, "model_calls": 1, "provider_failed": True})

    def test_hard_budget_partition_and_public_reflection(self):
        with tempfile.TemporaryDirectory() as root:
            adapter = OnlinePromptAdapter(self.execute, self.cases(), Path(root) / "run", 2)
            candidate = {"operating_policy": ""}
            batch = adapter.evaluate(self.cases(), candidate, capture_traces=True)
            reflection = json.dumps(adapter.make_reflective_dataset(candidate, batch, ["operating_policy"]))
            self.assertNotIn("12345", reflection)
            self.assertNotIn("private_diagnostic", reflection)
            with self.assertRaises(EvaluationBudgetExhausted):
                adapter.evaluate(self.cases()[:1], candidate)
            self.assertEqual(adapter.evaluations, 2)
            with self.assertRaises(ValueError):
                OnlinePromptAdapter(self.execute, self.cases("screen"), Path(root) / "screen")

    def test_official_optimizer_drives_real_adapter_interface(self):
        from gepa import optimize
        with tempfile.TemporaryDirectory() as root:
            cases = self.cases() + self.cases("optimizer_validation")
            adapter = OnlinePromptAdapter(self.execute, cases, Path(root) / "evals", 20)
            def propose(candidate, reflective_dataset, components_to_update, **kwargs):
                self.assertTrue(reflective_dataset["operating_policy"])
                return {"operating_policy": "synthetic test strategy"}
            result = optimize(seed_candidate={"operating_policy": ""}, trainset=cases[:2], valset=cases[2:],
                              adapter=adapter, custom_candidate_proposer=propose,
                              candidate_selection_strategy="pareto", skip_perfect_score=False,
                              reflection_minibatch_size=2, max_metric_calls=10,
                              run_dir=str(Path(root) / "optimizer"), cache_evaluation=False,
                              display_progress_bar=False, seed=0)
            self.assertEqual(result.best_candidate["operating_policy"], "synthetic test strategy")
            self.assertGreater(adapter.evaluations, 2)
            self.assertLessEqual(adapter.evaluations, 20)


if __name__ == "__main__":
    unittest.main()
