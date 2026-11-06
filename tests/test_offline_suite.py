"""Offline campaign evidence and resumption tests; no simulation or provider."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from repro.offline import suite


class OfflineSuiteTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.out = self.root / "campaign"
        self.config = {"offline_budget_s": 120.0, "outer_grace_s": 30.0,
                       "development_only": True, "jobs": 1, "scheduling": "task_seed_serial"}
        self.implementation = {"environment": {"python_executable": sys.executable}, "offline_sources": {"source": "hash"}}
        self.bundle = {"bundle_sha256": "b" * 64, "source_development_cost": {"selected_cells": {"input_tokens": 123}},
                       "policies": {task: {"responses": [{"source": 1}, {"source": 2}], "response_sequence_sha256": "r" * 64,
                                           "source_environment_success": False,
                                           "source_pair_evidence": {"initial_scene_sha256": "s" * 64,
                                              "initial_observation_sha256": "o" * 64, "initial_images": [],
                                              "trajectory_sha256": "t" * 64 if task == "ActiveTrack" else None}}
                                    for task in suite.TASKS}}

    def tearDown(self):
        self.temporary.cleanup()

    def manifest(self, tasks=None, seeds=None):
        plan = suite.make_plan(tasks or ["NeedleReach"], seeds or [0, 1], self.config)
        data = json.dumps(self.bundle).encode()
        return suite.prepare_manifest(self.out, self.config, plan, self.bundle, data, self.implementation, resume=False)

    def result(self, cell, status="completed", success=False, **updates):
        result = {"schema": suite.RESULT_SCHEMA, "task": cell["task"], "seed": cell["seed"],
                  "bundle_sha256": self.bundle["bundle_sha256"], "source_cell_id": cell["source_cell_id"],
                  "split": "development", "development_stratum": cell["development_stratum"],
                  "max_episode_steps": cell["max_episode_steps"], "offline_budget_s": cell["offline_budget_s"],
                  "status": status, "environment_success": success, "error": None,
                  "evaluation_model_calls": 0, "evaluation_tokens": 0, "network_requests": 0,
                  "recorded_responses_available": 2, "recorded_responses_consumed": 2,
                  "response_sequence_sha256": "r" * 64, "native_dispatch": {"status": status, "requests": 2},
                  "env_steps": 6, "trajectory_seed": cell["seed"] if cell["task"] == "ActiveTrack" else None,
                  **self.bundle["policies"][cell["task"]]["source_pair_evidence"]}
        result.update(updates)
        return result

    def save_terminal(self, manifest, cell, result=None, *, exit_code=0, timed_out=False):
        directory = self.out / cell["cell_id"]
        suite._write_new(directory / "execution.json", {"schema": suite.SCHEMA, "cell_id": cell["cell_id"],
            "manifest_sha256": manifest["identity_sha256"], "bundle_sha256": self.bundle["bundle_sha256"],
            "exit_code": exit_code, "timed_out": timed_out, "pid": 123, "wall_s": 1})
        if result is not None:
            suite._write_new(directory / "result.json", result)

    def test_default_plan_all_ten_sources_and_only_development_seeds(self):
        plan = suite.make_plan(list(suite.TASKS), [0], self.config)
        self.assertEqual(len(plan), 10)
        self.assertTrue(all(row["development_stratum"] == "seen_source_seed" for row in plan))
        self.assertEqual(plan[-1]["max_episode_steps"], 500)
        self.assertEqual(plan[0]["outer_timeout_s"], 150)
        for seeds in ([40], [-1], [0, 0], [], [True]):
            with self.assertRaises(ValueError):
                suite.make_plan(["NeedleReach"], seeds, self.config)

    def test_manifest_freezes_original_bundle_bytes_source_and_environment(self):
        manifest = self.manifest()
        original = (self.out / "source_bundle.json").read_bytes()
        resumed = suite.prepare_manifest(self.out, self.config, manifest["identity"]["planned_cells"],
            self.bundle, original, self.implementation, resume=True)
        self.assertEqual(resumed, manifest)
        for config, data, implementation in (({**self.config, "offline_budget_s": 1}, original, self.implementation),
                                             (self.config, original + b" ", self.implementation),
                                             (self.config, original, {**self.implementation, "environment": {}})):
            with self.assertRaises(suite.CampaignError):
                suite.prepare_manifest(self.out, config, manifest["identity"]["planned_cells"],
                                       self.bundle, data, implementation, resume=True)
        self.assertEqual((self.out / "source_bundle.json").read_bytes(), original)

    def test_changed_frozen_bundle_copy_blocks_resume(self):
        manifest = self.manifest()
        original = (self.out / "source_bundle.json").read_bytes()
        (self.out / "source_bundle.json").write_bytes(original + b" ")
        with self.assertRaisesRegex(suite.CampaignError, "bundle copy changed"):
            suite.prepare_manifest(self.out, self.config, manifest["identity"]["planned_cells"], self.bundle,
                                   original, self.implementation, resume=True)

    def test_policy_failure_is_never_replaced_source_cost_once_and_strata_separate(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first))
        before = (self.out / first["cell_id"] / "result.json").read_bytes()
        calls = []
        def runner(command, **kwargs):
            calls.append(command)
            self.assertIn(str(self.out / "source_bundle.json"), command)
            self.assertEqual(kwargs["timeout_s"], 150)
            suite._write_new(self.out / second["cell_id"] / "result.json", self.result(second, success=True))
            return {"exit_code": 0, "timed_out": False, "pid": 44, "wall_s": 1}
        summary = suite.execute_campaign(self.out, self.root, manifest, self.bundle, runner=runner,
                                         implementation_provider=lambda: self.implementation)
        self.assertEqual(len(calls), 1)
        self.assertEqual(summary["planned_episodes"], 2)
        self.assertTrue(summary["qualified_complete"])
        self.assertEqual(summary["observed_success_fraction_planned"], .5)
        self.assertEqual(summary["development_strata"]["seen_source_seed"]["successes"], 0)
        self.assertEqual(summary["development_strata"]["other_development_seed"]["successes"], 1)
        self.assertEqual(summary["source_development_cost"]["selected_cells"]["input_tokens"], 123)
        self.assertEqual(summary["evaluation"]["recorded_dispatches_in_valid_results"], 4)
        self.assertEqual(summary["evaluation"]["model_calls_in_valid_results"], 0)
        self.assertEqual((self.out / first["cell_id"] / "result.json").read_bytes(), before)

    def test_unknown_prior_attempt_blocks_launch_without_pid_guesses(self):
        manifest = self.manifest()
        first = manifest["identity"]["planned_cells"][0]
        suite._write_new(self.out / first["cell_id"] / "process.json", {"pid": 999999999})
        with patch.object(suite.os, "kill") as kill:
            with self.assertRaises(suite.CampaignError):
                suite.execute_campaign(self.out, self.root, manifest, self.bundle,
                    runner=lambda *a, **kw: self.fail("must not launch"), implementation_provider=lambda: self.implementation)
            kill.assert_not_called()
        self.assertEqual(suite.summarize(self.out, manifest, self.bundle)["counts"]["unknown_process"], 1)

    def test_watchdog_interruption_retains_unknown_and_prevents_replacement(self):
        manifest = self.manifest()
        def interrupted(*args, **kwargs):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            suite.execute_campaign(self.out, self.root, manifest, self.bundle, runner=interrupted,
                                   implementation_provider=lambda: self.implementation)
        summary = suite.summarize(self.out, manifest, self.bundle)
        self.assertEqual(summary["terminal_episodes"], 0)
        self.assertEqual(summary["counts"]["unknown_process"], 1)

    def test_terminal_timeout_and_infrastructure_failures_are_preserved(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, exit_code=-15, timed_out=True)
        self.save_terminal(manifest, second, exit_code=2)
        summary = suite.execute_campaign(self.out, self.root, manifest, self.bundle,
            runner=lambda *a, **kw: self.fail("terminal episodes must not be rerun"),
            implementation_provider=lambda: self.implementation)
        self.assertTrue(summary["complete"])
        self.assertFalse(summary["qualified_complete"])
        self.assertEqual(summary["counts"]["timeout"], 1)
        self.assertEqual(summary["counts"]["infrastructure_failure"], 1)
        self.assertEqual(summary["evaluation"]["verified_zero_api_episodes"], 0)

    def test_malformed_is_scored_policy_outcome_and_timeout_can_preserve_success(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first, status="malformed"))
        self.save_terminal(manifest, second, self.result(second, status="timeout", success=True))
        summary = suite.summarize(self.out, manifest, self.bundle)
        self.assertEqual(summary["valid_environment_successes"], 1)
        self.assertEqual(summary["counts"]["policy_failure"], 1)
        self.assertEqual(summary["counts"]["timeout"], 1)
        self.assertTrue(summary["qualified_complete"])

    def test_missing_or_inconsistent_no_api_and_native_evidence_is_invalid(self):
        cases = {"model_calls": {"evaluation_model_calls": 1}, "network": {"network_requests": 1},
                 "missing_tokens": {"evaluation_tokens": None}, "unknown_status": {"status": "starting"},
                 "wrong_dispatch": {"native_dispatch": {"status": "completed", "requests": 1}},
                 "wrong_source": {"source_cell_id": "NeedleReach_s1_cells"},
                 "wrong_policy": {"response_sequence_sha256": "wrong"},
                 "too_many_responses": {"recorded_responses_consumed": 3},
                 "wrong_horizon": {"max_episode_steps": 100}, "excess_steps": {"env_steps": 51},
                 "wrong_scene": {"initial_scene_sha256": "x" * 64}}
        for name, updates in cases.items():
            with self.subTest(name=name):
                self.out = self.root / name
                manifest = self.manifest()
                first = manifest["identity"]["planned_cells"][0]
                self.save_terminal(manifest, first, self.result(first, success=True, **updates))
                summary = suite.summarize(self.out, manifest, self.bundle)
                self.assertEqual(summary["valid_results"], 0)
                self.assertEqual(summary["valid_environment_successes"], 0)
                self.assertEqual(summary["counts"]["infrastructure_failure"], 1)

    def test_active_track_checks_seed_and_source_trajectory(self):
        manifest = self.manifest(["ActiveTrack"])
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first, trajectory_sha256="x" * 64))
        self.save_terminal(manifest, second, self.result(second, trajectory_seed=0))
        self.assertEqual(suite.summarize(self.out, manifest, self.bundle)["valid_results"], 0)

    def test_active_track_success_requires_entire_horizon_but_full_horizon_failure_is_valid(self):
        manifest = self.manifest(["ActiveTrack"])
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first, success=False, env_steps=500))
        self.save_terminal(manifest, second, self.result(second, success=True, env_steps=499))
        summary = suite.summarize(self.out, manifest, self.bundle)
        self.assertEqual(summary["valid_results"], 1)
        self.assertEqual(summary["valid_environment_successes"], 0)
        self.assertEqual(summary["counts"]["policy_failure"], 1)
        self.assertEqual(summary["counts"]["infrastructure_failure"], 1)

    def test_source_or_bundle_drift_blocks_launch(self):
        manifest = self.manifest()
        with self.assertRaisesRegex(suite.CampaignError, "source or environment"):
            suite.execute_campaign(self.out, self.root, manifest, self.bundle,
                runner=lambda *a, **kw: self.fail("must not launch"), implementation_provider=lambda: {})
        with (self.out / "source_bundle.json").open("ab") as handle:
            handle.write(b" ")
        with self.assertRaisesRegex(suite.CampaignError, "bundle changed"):
            suite.execute_campaign(self.out, self.root, manifest, self.bundle,
                runner=lambda *a, **kw: self.fail("must not launch"), implementation_provider=lambda: self.implementation)

    def test_kernel_lock_covers_manifest_and_releases(self):
        with suite.suite_lock(self.out):
            with self.assertRaises(suite.CampaignError):
                with suite.suite_lock(self.out):
                    self.fail("second owner")
            self.manifest()
        with suite.suite_lock(self.out):
            self.assertTrue((self.out / "manifest.json").exists())

    def test_default_cli_verifies_bundle_and_only_plans(self):
        source = self.root / "input-bundle.json"
        source.write_text(json.dumps(self.bundle), encoding="utf-8")
        with patch("repro.offline.bundle.verify_runtime") as verify, \
             patch("repro.offline.identity.implementation_identity", return_value=self.implementation), \
             patch.object(suite, "execute_campaign") as launch:
            self.assertEqual(suite.main(["--bundle", str(source), "--out", str(self.out)]), 0)
            verify.assert_called_once_with(self.bundle)
            launch.assert_not_called()
        self.assertEqual(json.loads((self.out / "summary.json").read_text())["planned_episodes"], 10)


if __name__ == "__main__":
    unittest.main()
