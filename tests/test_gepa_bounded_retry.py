from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "resources/external/gepa/src"))
from repro.gepa_bounded_retry.study import ConstraintAdapter


class ConstraintTests(unittest.TestCase):
    def cases(self, split):
        return [{"id": split, "task": "synthetic", "seed": 0, "split": split}]

    def test_invalid_policy_has_no_robot_failure_or_episode_charge(self):
        called = []
        with tempfile.TemporaryDirectory() as root:
            adapter = ConstraintAdapter(lambda *a: called.append(a), self.cases("train"), Path(root) / "evals", 5)
            batch = adapter.evaluate(self.cases("train"), {"operating_policy": "x" * 4097}, True)
            self.assertEqual(called, [])
            self.assertEqual(adapter.evaluations, 0)
            self.assertEqual(batch.num_metric_calls, 0)
            self.assertEqual(batch.scores, [-1.0])
            self.assertNotIn("success", batch.outputs[0])
            self.assertFalse(batch.outputs[0]["robot_evaluated"])
            with self.assertRaises(ValueError):
                adapter.evaluate(self.cases("screen"), {"operating_policy": "x" * 4097})

    def test_official_optimizer_continues_after_constraint_rejection(self):
        from gepa import optimize
        proposals = []
        executed = []

        def execute(case, candidate, folder):
            executed.append(candidate)
            return {"success": True, "model_calls": 4 if not candidate["operating_policy"] else 2,
                    "provider_failed": False, "public_trace": [{"role": "tool", "content": "synthetic"}]}

        def propose(*args, **kwargs):
            proposals.append(1)
            return {"operating_policy": "x" * 4097 if len(proposals) == 1 else "synthetic valid proposal"}

        with tempfile.TemporaryDirectory() as root:
            train, val = self.cases("train"), self.cases("optimizer_validation")
            adapter = ConstraintAdapter(execute, train + val, Path(root) / "evals", 10)
            result = optimize(seed_candidate={"operating_policy": ""}, trainset=train, valset=val,
                              adapter=adapter, custom_candidate_proposer=propose,
                              stop_callbacks=[lambda state: len(proposals) >= 2],
                              candidate_selection_strategy="pareto", skip_perfect_score=False,
                              reflection_minibatch_size=1, max_metric_calls=10, cache_evaluation=False,
                              run_dir=str(Path(root) / "optimizer"), display_progress_bar=False, seed=0)
            self.assertEqual(adapter.rejections, 1)
            self.assertEqual(result.best_candidate["operating_policy"], "synthetic valid proposal")
            self.assertTrue(all(len(c["operating_policy"]) <= 4096 for c in executed))
            self.assertEqual(adapter.evaluations, len(executed))


if __name__ == "__main__":
    unittest.main()
