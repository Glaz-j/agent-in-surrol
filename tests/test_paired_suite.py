"""Campaign protocol tests: no provider requests and no simulator execution."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from repro.paired import suite


class PairedSuiteTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.out = self.root / "campaign"
        self.config = {
            "model": "gpt-6-astra", "model_reply_budget": 40, "reasoning": "high", "max_tokens": 8192,
            "feedback": "pure", "images": "on-demand", "budget_s": 600.0, "bimanual_budget_s": 1200.0,
            "outer_grace_s": 60.0, "base_url": "http://127.0.0.1:8317/v1", "api_key_env": "TEST_KEY_NAME",
            "correction_version": suite.CORRECTION_VERSION, "fake": True, "tool_choice": "required", "nudges": 0,
            "interface_call_ceiling": None, "scheduling": "task_seed_interface_interleaved", "jobs": 1,
        }
        self.sources = {"sha256": "source-identity", "files": {"repro/paired/episode.py": "digest"}}

    def tearDown(self):
        self.temporary.cleanup()

    def manifest(self, tasks=None):
        plan = suite.make_plan(tasks or ["NeedleReach"], [0], self.config)
        return suite.prepare_manifest(self.out, self.root, self.config, plan, self.sources, resume=False)

    def result(self, cell, *, success=False, status="completed", **updates):
        result = {
            "task": cell["task"], "seed": cell["seed"], "interface": cell["interface"],
            "fake": True, "model": "FAKE_NO_PROVIDER", "environment_success": success, "status": status,
            "error": None, "generation": {"status": status},
            "correction_version": self.config["correction_version"],
            "max_episode_steps": cell["max_episode_steps"],
            "trajectory_seed": cell["trajectory_seed"] if cell["task"] == "ActiveTrack" else None,
            "trajectory_sha256": "c" * 64 if cell["task"] == "ActiveTrack" else None,
            "initial_scene_sha256": "a" * 64, "initial_observation_sha256": "b" * 64,
            "initial_images": [], "common_context_sha256": "d" * 64,
            "tool_schema_sha256": ("e" if cell["interface"] == "cells" else "f") * 64,
            "protocol": {
                "interface": cell["interface"], "model_reply_budget": 40, "budget_s": cell["budget_s"],
                "feedback": "pure", "images": "on-demand", "tool_choice": "required", "nudges": 0,
                "max_tokens": 8192, "reasoning_effort": "high", "interface_call_ceiling": None,
            },
            "accounting": {"successful_model_replies": 1, "http_attempts": 1, "generation_status": status},
        }
        result.update(updates)
        return result

    def save_terminal(self, manifest, cell, result=None, *, timed_out=False, exit_code=0):
        directory = self.out / cell["cell_id"]
        suite._write_new(directory / "execution.json", {
            "cell_id": cell["cell_id"], "manifest_sha256": manifest["identity_sha256"],
            "exit_code": exit_code, "timed_out": timed_out, "pid": 123, "wall_s": 1,
        })
        if result is not None:
            suite._write_new(directory / "result.json", result)

    def provider_result(self, cell, responses=None):
        responses = responses if responses is not None else [{
            "attempt": 1, "status_code": 200, "response_model": self.config["model"],
            "valid_reply": True, "usage": {"prompt_tokens": 10, "completion_tokens": 2},
        }]
        result = self.result(cell, fake=False, model=self.config["model"])
        result["generation"]["response_models"] = responses
        result["accounting"]["http_attempts"] = len(responses)
        result["accounting"]["successful_model_replies"] = sum(row["valid_reply"] for row in responses)
        return result

    def save_provider_journal(self, cell, responses):
        path = self.out / cell["cell_id"] / "runtime/responses.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as handle:
            for response in responses:
                handle.write(json.dumps(response) + "\n")

    def test_default_pilot_has_twenty_interleaved_cells_and_task_budgets(self):
        plan = suite.make_plan(list(suite.TASKS), [0], self.config)
        self.assertEqual(len(plan), 20)
        self.assertEqual(len({cell["cell_id"] for cell in plan}), 20)
        for first, second in zip(plan[::2], plan[1::2]):
            self.assertEqual((first["task"], first["seed"]), (second["task"], second["seed"]))
            self.assertEqual((first["interface"], second["interface"]), suite.INTERFACES)
            self.assertGreater(first["outer_timeout_s"], first["budget_s"])
        self.assertEqual(next(c for c in plan if c["task"] == "BiPegTransfer")["budget_s"], 1200)
        self.assertEqual(next(c for c in plan if c["task"] == "ActiveTrack")["max_episode_steps"], 500)

    def test_manifest_resume_is_content_based_and_rejects_configuration_drift(self):
        with patch.object(suite, "_git_head", return_value="commit-before-results"):
            manifest = self.manifest()
        with patch.object(suite, "_git_head", return_value="commit-after-results"):
            resumed = suite.prepare_manifest(self.out, self.root, self.config,
                manifest["identity"]["planned_cells"], self.sources, resume=True)
        self.assertEqual(resumed["identity_sha256"], manifest["identity_sha256"])
        for config, sources in (({**self.config, "model_reply_budget": 41}, self.sources),
                                (self.config, {**self.sources, "sha256": "changed"})):
            with self.assertRaises(suite.CampaignError):
                suite.prepare_manifest(self.out, self.root, config,
                    manifest["identity"]["planned_cells"], sources, resume=True)

    def test_manifest_cannot_be_silently_overwritten(self):
        self.manifest()
        before = (self.out / "manifest.json").read_bytes()
        with self.assertRaises(suite.CampaignError):
            self.manifest()
        self.assertEqual((self.out / "manifest.json").read_bytes(), before)

    def test_terminal_policy_failure_is_not_retried_and_denominator_stays_fixed(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first))
        before = (self.out / first["cell_id"] / "result.json").read_bytes()
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            self.assertEqual(kwargs["timeout_s"], second["outer_timeout_s"])
            self.assertIsNone(kwargs["env"])
            self.assertIn("--fake", command)
            suite._write_new(self.out / second["cell_id"] / "result.json", self.result(second, success=True))
            return {"exit_code": 0, "timed_out": False, "pid": 55, "wall_s": 1}

        partial = suite.summarize(self.out, manifest)
        self.assertEqual(partial["planned_episodes"], 2)
        self.assertFalse(partial["qualified_complete"])
        final = suite.execute_campaign(self.out, self.root, manifest, runner=runner,
                                       source_provider=lambda: self.sources)
        self.assertEqual(len(calls), 1)
        self.assertEqual(final["counts"]["policy_failure"], 1)
        self.assertEqual(final["observed_success_fraction_planned"], .5)
        self.assertTrue(final["qualified_complete"])
        self.assertFalse(final["is_model_benchmark"])
        self.assertEqual((self.out / first["cell_id"] / "result.json").read_bytes(), before)

    def test_unknown_prior_process_blocks_resume_without_guessing_from_pid(self):
        manifest = self.manifest()
        first = manifest["identity"]["planned_cells"][0]
        suite._write_new(self.out / first["cell_id"] / "process.json", {"pid": 999999999})
        with patch.object(suite.os, "kill") as kill:
            with self.assertRaises(suite.CampaignError):
                suite.execute_campaign(self.out, self.root, manifest,
                    runner=lambda *args, **kwargs: self.fail("must not launch"), source_provider=lambda: self.sources)
            kill.assert_not_called()
        self.assertEqual(suite.summarize(self.out, manifest)["counts"]["unknown_process"], 1)

    def test_result_without_terminal_execution_is_not_counted_as_success(self):
        manifest = self.manifest()
        first = manifest["identity"]["planned_cells"][0]
        suite._write_new(self.out / first["cell_id"] / "result.json", self.result(first, success=True))
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["counts"]["success"], 0)
        self.assertEqual(summary["terminal_episodes"], 0)

    def test_scene_and_image_mismatches_disqualify_pairs_but_schema_difference_is_expected(self):
        for differing in ("initial_scene_sha256", "initial_observation_sha256", "common_context_sha256", "initial_images"):
            with self.subTest(differing=differing):
                self.out = self.root / differing
                manifest = self.manifest()
                first, second = manifest["identity"]["planned_cells"]
                self.save_terminal(manifest, first, self.result(first))
                value = [{"name": "camera.png", "sha256": "e" * 64}] if differing == "initial_images" else "f" * 64
                self.save_terminal(manifest, second, self.result(second, **{differing: value}))
                summary = suite.summarize(self.out, manifest)
                self.assertTrue(summary["complete"])
                self.assertFalse(summary["qualified_complete"])
                self.assertEqual(summary["pairs"][0]["state"], "pair_mismatch")
                self.assertEqual(summary["pairs"][0]["differences"], [differing])

    def test_active_track_requires_matching_seed_and_trajectory_fingerprint(self):
        manifest = self.manifest(["ActiveTrack"])
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first))
        self.save_terminal(manifest, second, self.result(second, trajectory_sha256="e" * 64))
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["pairs"][0]["differences"], ["trajectory_sha256"])
        self.assertFalse(summary["qualified_complete"])

    def test_missing_pair_evidence_is_not_equivalent_to_matching_nulls(self):
        manifest = self.manifest()
        for cell in manifest["identity"]["planned_cells"]:
            self.save_terminal(manifest, cell, self.result(cell, initial_scene_sha256=None))
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["pairs"][0]["state"], "incomplete_evidence")
        self.assertFalse(summary["qualified_complete"])

    def test_outer_timeout_and_missing_result_are_terminal_and_never_retried(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, timed_out=True, exit_code=-15)
        self.save_terminal(manifest, second)
        summary = suite.execute_campaign(self.out, self.root, manifest,
            runner=lambda *args, **kwargs: self.fail("terminal failures must not be retried"),
            source_provider=lambda: self.sources)
        self.assertEqual(summary["counts"]["timeout"], 1)
        self.assertEqual(summary["counts"]["infrastructure_failure"], 1)
        self.assertEqual(summary["observed_success_fraction_planned"], 0)
        self.assertTrue(summary["complete"])
        self.assertFalse(summary["qualified_complete"])

    def test_runtime_timeout_with_full_result_is_a_scored_budget_failure(self):
        manifest = self.manifest()
        for cell in manifest["identity"]["planned_cells"]:
            self.save_terminal(manifest, cell, self.result(cell, status="timeout"))
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["counts"]["timeout"], 2)
        self.assertTrue(summary["qualified_complete"])

    def test_model_malformed_is_policy_failure_and_timeout_preserves_native_success(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first, status="malformed"))
        self.save_terminal(manifest, second, self.result(second, status="timeout", success=True))
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["counts"]["policy_failure"], 1)
        self.assertEqual(summary["counts"]["timeout"], 1)
        self.assertEqual(summary["counts"]["infrastructure_failure"], 0)
        self.assertEqual(summary["completion_status_counts"]["malformed"], 1)
        self.assertEqual(summary["valid_environment_successes"], 1)
        self.assertEqual(summary["observed_success_fraction_planned"], .5)
        self.assertTrue(summary["qualified_complete"])

    def test_unrecognized_or_inconsistent_native_status_is_never_a_valid_outcome(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        self.save_terminal(manifest, first, self.result(first, status="starting", success=True))
        inconsistent = self.result(second, success=True)
        inconsistent["generation"]["status"] = "timeout"
        self.save_terminal(manifest, second, inconsistent)
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["valid_results"], 0)
        self.assertEqual(summary["valid_environment_successes"], 0)
        self.assertEqual(summary["counts"]["infrastructure_failure"], 2)

    def test_kernel_lock_excludes_other_owners_and_releases_without_pid_heuristics(self):
        with suite.suite_lock(self.out):
            with self.assertRaises(suite.CampaignError):
                with suite.suite_lock(self.out):
                    self.fail("second owner entered")
        with suite.suite_lock(self.out):
            manifest = self.manifest()
        self.assertTrue((self.out / "manifest.json").exists())
        self.assertEqual(len(manifest["identity"]["planned_cells"]), 2)

    def test_environment_version_drift_is_part_of_resume_identity(self):
        self.config["runtime_environment"] = {"python_executable": "/env/bin/python", "packages": {"numpy": "1.23.5"}}
        manifest = self.manifest()
        changed = {**self.config, "runtime_environment": {"python_executable": "/env/bin/python", "packages": {"numpy": "2.0"}}}
        with self.assertRaises(suite.CampaignError):
            suite.prepare_manifest(self.out, self.root, changed, manifest["identity"]["planned_cells"],
                                   self.sources, resume=True)

    def test_mismatched_runtime_budget_or_excess_model_replies_are_not_valid_results(self):
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        wrong = self.result(first)
        wrong["protocol"]["model_reply_budget"] = 41
        self.save_terminal(manifest, first, wrong)
        wrong = self.result(second)
        wrong["accounting"]["successful_model_replies"] = 41
        wrong["accounting"]["http_attempts"] = 41
        self.save_terminal(manifest, second, wrong)
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["counts"]["infrastructure_failure"], 2)

    def test_source_changes_are_rejected_before_any_episode_is_launched(self):
        manifest = self.manifest()
        with self.assertRaises(suite.CampaignError):
            suite.execute_campaign(self.out, self.root, manifest,
                runner=lambda *args, **kwargs: self.fail("must not launch"), source_provider=lambda: {})
        self.assertFalse(any((self.out / cell["cell_id"]).exists() for cell in manifest["identity"]["planned_cells"]))

    def test_watchdog_exception_leaves_unknown_provenance_and_preserves_attempt(self):
        manifest = self.manifest()
        def interrupted(*args, **kwargs):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            suite.execute_campaign(self.out, self.root, manifest, runner=interrupted,
                                   source_provider=lambda: self.sources)
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["counts"]["unknown_process"], 1)
        self.assertEqual(summary["terminal_episodes"], 0)

    def test_default_cli_only_plans_and_never_calls_the_watchdog(self):
        with patch.object(suite, "source_identity", return_value=self.sources), \
                patch.object(suite, "execute_campaign") as launch:
            self.assertEqual(suite.main(["--out", str(self.out)]), 0)
            launch.assert_not_called()
        summary = json.loads((self.out / "summary.json").read_text())
        self.assertEqual(summary["planned_episodes"], 20)
        self.assertFalse(summary["complete"])

    def test_real_provider_metadata_and_usage_are_verified_per_valid_reply(self):
        self.config["fake"] = False
        manifest = self.manifest()
        for cell in manifest["identity"]["planned_cells"]:
            responses = [
                {"attempt": 1, "status_code": 429, "response_model": "gateway", "valid_reply": False, "usage": None},
                {"attempt": 2, "status_code": 200, "response_model": "gpt-6-astra", "valid_reply": True,
                 "usage": {"prompt_tokens": 11, "completion_tokens": 3}},
            ]
            self.save_terminal(manifest, cell, self.provider_result(cell, responses))
            self.save_provider_journal(cell, responses)
        summary = suite.summarize(self.out, manifest)
        self.assertTrue(summary["qualified_complete"])
        self.assertEqual(summary["provider_audit_failures"], 0)
        self.assertTrue(all(row["provider_audit"]["state"] == "verified" for row in summary["episodes"]))

    def test_real_provider_missing_changed_or_invalid_metadata_disqualifies_result(self):
        self.config["fake"] = False
        cases = {
            "missing_model": {"response_model": None},
            "changed_model": {"response_model": "other-model"},
            "missing_usage": {"usage": None},
            "negative_tokens": {"usage": {"completion_tokens": -1}},
            "invalid_tokens": {"usage": {"prompt_tokens": True}},
            "invalid_status": {"status_code": 201},
            "invalid_marker": {"valid_reply": 1},
        }
        for name, updates in cases.items():
            with self.subTest(name=name):
                self.out = self.root / name
                manifest = self.manifest()
                cell = manifest["identity"]["planned_cells"][0]
                result = self.provider_result(cell)
                result["generation"]["response_models"][0].update(updates)
                self.save_terminal(manifest, cell, result)
                self.save_provider_journal(cell, result["generation"]["response_models"])
                summary = suite.summarize(self.out, manifest)
                self.assertEqual(summary["provider_audit_failures"], 1)
                self.assertEqual(summary["valid_results"], 0)
                self.assertEqual(summary["terminal_episodes"], 1)
                self.assertFalse(summary["complete"])

    def test_real_provider_journal_missing_inconsistent_or_empty_blocks_continuation(self):
        self.config["fake"] = False
        for name in ("missing", "inconsistent", "empty", "count_drift"):
            with self.subTest(name=name):
                self.out = self.root / name
                manifest = self.manifest()
                cell = manifest["identity"]["planned_cells"][0]
                result = self.provider_result(cell, [] if name == "empty" else None)
                if name == "count_drift":
                    result["accounting"]["http_attempts"] = 2
                self.save_terminal(manifest, cell, result)
                if name != "missing":
                    responses = result["generation"]["response_models"]
                    if name == "inconsistent":
                        responses = [{**responses[0], "response_model": "other-model"}]
                    self.save_provider_journal(cell, responses)
                with self.assertRaisesRegex(suite.CampaignError, "provider metadata/usage"):
                    suite.execute_campaign(self.out, self.root, manifest,
                        runner=lambda *args, **kwargs: self.fail("must not launch after audit failure"),
                        source_provider=lambda: self.sources)

    def test_provider_audit_failure_stops_after_attempt_and_never_overwrites_or_retries(self):
        self.config["fake"] = False
        manifest = self.manifest()
        first, second = manifest["identity"]["planned_cells"]
        calls = []
        def runner(command, **kwargs):
            calls.append(command)
            self.assertNotIn("--fake", command)
            result = self.provider_result(first)
            result["generation"]["response_models"][0]["response_model"] = "changed-model"
            suite._write_new(self.out / first["cell_id"] / "result.json", result)
            self.save_provider_journal(first, result["generation"]["response_models"])
            return {"exit_code": 0, "timed_out": False, "pid": 55, "wall_s": 1}
        with self.assertRaisesRegex(suite.CampaignError, "subsequent episodes"):
            suite.execute_campaign(self.out, self.root, manifest, runner=runner,
                                   source_provider=lambda: self.sources)
        before = {p.name: p.read_bytes() for p in (self.out / first["cell_id"]).iterdir() if p.is_file()}
        with self.assertRaisesRegex(suite.CampaignError, "cannot launch"):
            suite.execute_campaign(self.out, self.root, manifest, runner=runner,
                                   source_provider=lambda: self.sources)
        self.assertEqual(len(calls), 1)
        self.assertFalse((self.out / second["cell_id"]).exists())
        self.assertEqual(before, {p.name: p.read_bytes() for p in (self.out / first["cell_id"]).iterdir() if p.is_file()})
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["terminal_episodes"], 1)
        self.assertEqual(summary["planned_episodes"], 2)
        self.assertEqual(summary["provider_audit_failures"], 1)

    def test_provider_evidence_missing_on_outer_timeout_preserves_timeout_classification(self):
        self.config["fake"] = False
        manifest = self.manifest()
        cell = manifest["identity"]["planned_cells"][0]
        self.save_terminal(manifest, cell, timed_out=True, exit_code=-15)
        summary = suite.summarize(self.out, manifest)
        self.assertEqual(summary["counts"]["timeout"], 1)
        self.assertEqual(summary["counts"]["infrastructure_failure"], 0)
        self.assertEqual(summary["provider_audit_failures"], 1)


if __name__ == "__main__":
    unittest.main()
