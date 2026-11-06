"""Audit hostile/incomplete evidence without calling a model or simulator."""
import copy
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts import report_astra_suite as audit


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "suite"
        self.root.mkdir()
        self.config = {"runtime": "openai", "model": "gpt-6-astra", "arm": "cells",
                       "budget_s": 600.0, "bimanual_budget_s": 1200.0, "max_turns": 40,
                       "timeout_s": 1500.0, "feedback": "rich", "images": "on-motion",
                       "reasoning": "high", "primitives": "full", "max_programs": None,
                       "base_url": "http://127.0.0.1:18317/v1", "openai_max_tokens": 8192,
                       "openai_nudges": 20, "openai_timeout_s": 900.0,
                       "openai_extra_body": {"reasoning_effort": "high"},
                       "openai_tool_choice": "auto", "openai_temperature": None, "tag": ""}
        self.manifest = {"schema": "pyrua-surrol-suite-v1", "config": self.config,
                         "cells": [{"task": t, "seed": s,
                                    "budget_s": 1200.0 if t in {"NeedleRegrasp", "BiPegTransfer"} else 600.0}
                                   for t in audit.TASKS for s in range(10)],
                         "source": {"adapter_sha256": "source-hash"},
                         "python": {"executable": "/python", "version": "3.11.17"}}
        self.save_manifest()

    def tearDown(self):
        self.temp.cleanup()

    def save_manifest(self):
        identity = {key: self.manifest[key] for key in audit.IDENTITY_KEYS}
        self.manifest["manifest_sha256"] = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
        write_json(self.root / "manifest.json", self.manifest)

    def cell(self, task="NeedleReach", seed=0, success=True, status="completed"):
        folder = self.root / f"{task}_s{seed}"
        folder.mkdir(exist_ok=True)
        options = {"model": self.config["model"], "max_turns": 40, "temperature": None,
                   "max_tokens": 8192, "extra_body": {"reasoning_effort": "high"},
                   "tool_choice": "auto", "nudges": 20, "request_timeout_s": 900.0}
        steps = 500 if task == "ActiveTrack" else 5
        result = {"schema": "pyrualean-episode-v2", "task": task, "seed": seed,
                  "model": "gpt-6-astra", "arm": "cells", "feedback": "rich",
                  "images": "on-motion", "max_turns": 40,
                  "timeout_s": 1200.0 if task in {"NeedleRegrasp", "BiPegTransfer"} else 600.0,
                  "reasoning_effort": "high", "max_programs": None,
                  "environment_success": success, "status": status, "calls": 1,
                  "stateful_calls": 1, "tool_turns": 1, "env_steps": steps,
                  "env_steps_total": steps, "max_episode_steps": 500 if task == "ActiveTrack" else 50,
                  "policy_wall_s": 2.0, "total_wall_s": 3.0,
                  "host": {"runtime": "openai", "primitive_set": "full", "base_url": self.config["base_url"]},
                  "generation": {"runtime": "openai", "model": "gpt-6-astra", "models": ["gpt-6-astra"],
                                 "base_url": self.config["base_url"], "options": options,
                                 "input_tokens": 100, "output_tokens": 10, "total_tokens": 110,
                                 "cached_input_tokens": 80, "reasoning_output_tokens": 5,
                                 "requests": 1, "messages": 3, "status": "completed", "errors": [], "elapsed_s": 2.0}}
        write_json(folder / "result.json", result)
        write_json(folder / "suite-execution.json", {"manifest_sha256": self.manifest["manifest_sha256"],
                                                     "terminal": "exited", "exit_code": 0, "wall_s": 4.0})
        call = {"index": 0, "tool": "move_to", "stateful": True, "ok": True, "env_steps": steps}
        (folder / "calls.jsonl").write_text(json.dumps(call) + "\n", encoding="utf-8")
        write_json(folder / "tool_turns.json", [{"index": 0, "tool": "python", "ok": True}])
        write_json(folder / "messages.json", [{"role": "user", "content": "task"},
                   {"role": "assistant", "tool_calls": [{"id": "call1", "type": "function",
                                                           "function": {"name": "python", "arguments": "{}"}}]},
                   {"role": "tool", "tool_call_id": "call1", "content": "done"}])
        events = [{"type": "request", "ok": True, "status_code": 200},
                  {"type": "assistant", "usage": {"prompt": 100, "completion": 10, "cached": 80, "reasoning": 5}}]
        with gzip.open(folder / "openai_events.jsonl.gz", "wt", encoding="utf-8") as handle:
            handle.write("\n".join(json.dumps(e) for e in events))
        return folder, result

    def snapshot(self):
        return audit.build_report(self.root, require_final=False)

    def all_cells(self):
        for task in audit.TASKS:
            for seed in range(10): self.cell(task, seed)

    def test_partial_success_has_fixed_denominator_and_cannot_be_final(self):
        self.cell()
        data = self.snapshot()
        self.assertEqual(data["overall_mixed_outcome"]["fixed_denominator_rate"], .01)
        self.assertEqual(data["overall_mixed_outcome"]["pending"], 99)
        self.assertIn("NOT A FINAL BENCHMARK", audit.markdown(data))
        with self.assertRaisesRegex(audit.AuditError, "refusing final"):
            audit.build_report(self.root)

    def test_full_plan_and_audited_success_separate_survival(self):
        self.all_cells()
        data = audit.build_report(self.root)
        self.assertEqual(data["state"], "final")
        self.assertTrue(data["complete_benchmark"])
        self.assertEqual(data["goal_tasks"]["planned"], 90)
        self.assertEqual(data["active_track_survival"]["successes"], 10)
        self.assertEqual(data["by_task"][-1]["metric"], "survival_500_steps")
        self.assertEqual(data["overall_mixed_outcome"]["total_tokens"]["sum"], 11000)
        self.assertEqual(data["overall_mixed_outcome"]["total_tokens"]["observed_cells"], 100)
        self.assertFalse(data["protocol"]["provider_returned_model_verified"])
        self.assertIn("openai_events.jsonl.gz", str(data["cells"][0]["evidence"]))

    def test_manifest_checksum_and_rehashed_duplicate_plan_are_rejected(self):
        bad = copy.deepcopy(self.manifest)
        bad["config"]["model"] = "other"
        write_json(self.root / "manifest.json", bad)
        with self.assertRaisesRegex(audit.AuditError, "checksum"):
            self.snapshot()
        self.manifest["cells"][-1] = copy.deepcopy(self.manifest["cells"][0])
        self.save_manifest()
        with self.assertRaisesRegex(audit.AuditError, "exactly once"):
            self.snapshot()

    def test_nonterminal_result_does_not_count_as_success(self):
        folder, _ = self.cell()
        (folder / "suite-execution.json").unlink()
        row = self.snapshot()["cells"][0]
        self.assertEqual(row["category"], "pending")
        self.assertIsNone(row["environment_success"])

    def test_resigned_manifest_still_cannot_contradict_configured_budget(self):
        cell = next(c for c in self.manifest["cells"] if c["task"] == "NeedleRegrasp")
        cell["budget_s"] = 600.0
        self.save_manifest()
        with self.assertRaisesRegex(audit.AuditError, "budget contradicts"):
            self.snapshot()

    def test_numeric_truth_and_protocol_mismatch_do_not_count(self):
        folder, result = self.cell()
        result["environment_success"] = 1
        result["generation"]["options"]["extra_body"] = {"reasoning_effort": "low"}
        write_json(folder / "result.json", result)
        data = self.snapshot()
        self.assertEqual(data["state"], "invalid")
        self.assertEqual(data["overall_mixed_outcome"]["successes"], 0)
        self.assertIn("environment_success must be a JSON boolean", data["cells"][0]["errors"])
        self.assertIn("generation.options.extra_body mismatch", data["cells"][0]["errors"])

    def test_success_cannot_hide_missing_terminal_result_or_outer_timeout(self):
        folder, _ = self.cell()
        write_json(folder / "suite-execution.json", {"manifest_sha256": self.manifest["manifest_sha256"],
                                                     "terminal": "outer_timeout", "exit_code": None, "wall_s": 1500.0})
        self.assertEqual(self.snapshot()["overall_mixed_outcome"]["successes"], 0)
        (folder / "result.json").unlink()
        data = self.snapshot()
        self.assertEqual(data["overall_mixed_outcome"]["infrastructure_errors"], 1)
        self.assertEqual(data["overall_mixed_outcome"]["planned"], 100)
        self.assertEqual(data["overall_mixed_outcome"]["total_tokens"]["observed_cells"], 0)

    def test_policy_failure_is_distinct_from_infrastructure(self):
        self.cell(success=False, status="call_budget")
        data = self.snapshot()["overall_mixed_outcome"]
        self.assertEqual(data["policy_failures"], 1)
        self.assertEqual(data["infrastructure_errors"], 0)
        self.assertEqual(data["completed_valid_outcomes"], 1)

    def test_all_terminal_with_infra_is_final_attempt_report_not_complete_benchmark(self):
        self.all_cells()
        folder = self.root / "NeedleReach_s0"
        (folder / "result.json").unlink()
        write_json(folder / "suite-execution.json", {"manifest_sha256": self.manifest["manifest_sha256"],
                                                     "terminal": "outer_timeout", "exit_code": None, "wall_s": 1500.0})
        data = audit.build_report(self.root)
        self.assertEqual(data["state"], "final")
        self.assertFalse(data["complete_benchmark"])
        self.assertEqual(data["overall_mixed_outcome"]["fixed_denominator_rate"], .99)
        self.assertEqual(data["overall_mixed_outcome"]["infrastructure_errors"], 1)

    def test_malformed_model_output_is_a_policy_failure(self):
        self.cell(success=False, status="malformed")
        data = self.snapshot()
        self.assertEqual(data["overall_mixed_outcome"]["policy_failures"], 1)
        self.assertEqual(data["overall_mixed_outcome"]["audit_error_cells"], 0)

    def test_provider_error_after_confirmed_goal_does_not_erase_outcome(self):
        folder, result = self.cell()
        result["generation"]["status"] = "error"
        result["generation"]["errors"] = ["failure after goal"]
        write_json(folder / "result.json", result)
        data = self.snapshot()
        self.assertEqual(data["overall_mixed_outcome"]["successes"], 1)
        self.assertEqual(data["overall_mixed_outcome"]["provider_error_cells"], 1)
        self.assertTrue(data["cells"][0]["warnings"])

    def test_missing_transcript_and_forged_call_count_are_detected(self):
        folder, result = self.cell()
        (folder / "messages.json").unlink()
        result["calls"] = 99
        write_json(folder / "result.json", result)
        errors = self.snapshot()["cells"][0]["errors"]
        self.assertIn("missing messages.json", errors)
        self.assertIn("ledger call count mismatch", errors)

    def test_event_usage_and_tool_ids_are_cross_checked(self):
        folder, result = self.cell()
        result["generation"]["input_tokens"] = 110
        result["generation"]["total_tokens"] = 120
        write_json(folder / "result.json", result)
        messages = json.loads((folder / "messages.json").read_text())
        messages[-1]["tool_call_id"] = "wrong"
        write_json(folder / "messages.json", messages)
        errors = self.snapshot()["cells"][0]["errors"]
        self.assertIn("event input_tokens mismatch", errors)
        self.assertIn("transcript tool-call IDs are inconsistent", errors)

    def test_active_track_success_requires_full_horizon(self):
        folder, result = self.cell("ActiveTrack")
        result["env_steps_total"] = 20
        write_json(folder / "result.json", result)
        data = self.snapshot()
        self.assertEqual(data["active_track_survival"]["successes"], 0)
        self.assertTrue(any("500-step" in e for e in data["cells"][90]["errors"]))

    def test_reference_is_recomputed_and_scope_checked(self):
        self.cell()
        rows = [{"task": c["task"], "seed": c["seed"], "success": c["seed"] != 9} for c in self.manifest["cells"]]
        reference = Path(self.temp.name) / "reference.json"
        write_json(reference, {"oracle": {"cells": rows, "successful": 999}, "expert": {"cells": rows}})
        data = audit.build_report(self.root, reference=reference, require_final=False)
        self.assertEqual(data["reference"]["by_task"][0]["oracle"]["successes"], 9)
        rows.pop()
        write_json(reference, {"oracle": {"cells": rows}, "expert": {"cells": rows}})
        with self.assertRaisesRegex(audit.AuditError, "reference cells"):
            audit.build_report(self.root, reference=reference, require_final=False)

    def test_cli_cannot_overwrite_suite_or_publish_partial_as_final(self):
        self.cell()
        before = (self.root / "manifest.json").read_bytes()
        self.assertEqual(audit.main(["--suite", str(self.root), "--out-dir", str(self.root)]), 2)
        output = Path(self.temp.name) / "output"
        self.assertEqual(audit.main(["--suite", str(self.root), "--out-dir", str(output)]), 2)
        self.assertFalse(output.exists())
        self.assertEqual(audit.main(["--suite", str(self.root), "--out-dir", str(output), "--allow-partial"]), 0)
        self.assertEqual((self.root / "manifest.json").read_bytes(), before)
        self.assertIn("NOT A FINAL", (output / "report.md").read_text(encoding="utf-8"))


class TrackingQualityTests(unittest.TestCase):
    @staticmethod
    def track(index, steps, mean, worst, *, count=None, target=None):
        summary = {"steps_used": steps, "mean_px": mean, "worst_px": worst}
        if count is not None:
            summary["sample_count"] = count
        return {"index": index, "tool": "track", "ok": True, "env_steps": steps,
                "kwargs": {"target_ndc": target}, "summary": summary}

    def test_single_full_horizon_call_retains_quality_without_inventing_sample_count(self):
        quality = audit.tracking_quality([self.track(0, 500, 2.0, 40.0)], 500)
        self.assertEqual(quality["whole_episode_mean_px"], 2.0)
        self.assertEqual(quality["whole_episode_worst_px"], 40.0)
        self.assertEqual(quality["track_covered_env_steps"], 500)
        self.assertIsNone(quality["recorded_sample_count"])
        self.assertEqual(quality["calls"][0]["sample_count_source"], "not_recorded")

    def test_multi_call_full_step_coverage_without_sample_counts_cannot_claim_episode_mean(self):
        calls = [self.track(0, 100, 1.0, 4.0), self.track(1, 400, 3.0, 10.0)]
        quality = audit.tracking_quality(calls, 500)
        self.assertEqual(quality["track_covered_env_steps"], 500)
        self.assertIsNone(quality["whole_episode_mean_px"])
        self.assertIsNone(quality["whole_episode_worst_px"])
        self.assertTrue(any("sample counts" in issue for issue in quality["issues"]))

    def test_multi_call_weighting_uses_actual_recorded_samples_not_step_counts(self):
        calls = [self.track(0, 100, 1.0, 4.0, count=101), self.track(1, 400, 3.0, 10.0, count=400)]
        quality = audit.tracking_quality(calls, 500)
        self.assertAlmostEqual(quality["whole_episode_mean_px"], 1301 / 501)
        self.assertNotEqual(quality["whole_episode_mean_px"], 2.6)
        self.assertEqual(quality["whole_episode_worst_px"], 10.0)
        self.assertEqual(quality["recorded_sample_count"], 501)

    def test_missing_cvc_history_means_partial_quality_even_if_episode_survived(self):
        calls = [self.track(0, 300, 1.0, 3.0, count=300), {"tool": "cvc", "env_steps": 200}]
        quality = audit.tracking_quality(calls, 500)
        self.assertEqual(quality["uncovered_env_steps"], 200)
        self.assertIsNone(quality["whole_episode_mean_px"])

    def test_zero_step_fallback_does_not_pollute_whole_horizon_mean(self):
        calls = [self.track(0, 500, 2.0, 30.0), self.track(1, 0, 90.0, 90.0)]
        quality = audit.tracking_quality(calls, 500)
        self.assertEqual(quality["whole_episode_mean_px"], 2.0)
        self.assertTrue(quality["calls"][1]["zero_step_fallback"])

    def test_noncenter_target_is_not_reported_as_center_tracking_error(self):
        quality = audit.tracking_quality([self.track(0, 500, 1.0, 20.0, target=[.5, 0])], 500)
        self.assertEqual(quality["whole_call_mean_px"], 1.0)
        self.assertIsNone(quality["whole_episode_mean_px"])
        self.assertFalse(quality["calls"][0]["target_is_image_center"])


if __name__ == "__main__":
    unittest.main()
