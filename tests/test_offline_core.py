"""Synthetic source evidence only; no provider and no held-out simulator run."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from repro.offline import bundle as module
from repro.offline import episode


class OfflinePairedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.identity = {"prototype_sha256": "prototype", "paired_sources": {"sha256": "source"},
                         "environment": {"python_version": "test"}}
        self.patch_identity = patch.object(module, "implementation_identity", return_value=self.identity)
        self.patch_identity.start()
        self.addCleanup(self.patch_identity.stop)
        self.manifest = {"identity_sha256": "manifest", "identity": {
            "config": {"fake": False, "runtime_environment": self.identity["environment"],
                       "feedback": "pure", "images": "on-demand", "tool_choice": "required", "nudges": 0,
                       "model_reply_budget": 40, "budget_s": 600, "bimanual_budget_s": 1200},
            "sources": self.identity["paired_sources"],
            "planned_cells": [{"task": task, "seed": 0, "interface": arm,
                               "cell_id": f"{task}_s0_{arm}", "max_episode_steps": 500 if task == "ActiveTrack" else 50,
                               "budget_s": 1200 if task in ("NeedleRegrasp", "BiPegTransfer") else 600}
                              for task in module.TASKS for arm in ("cells", "primitive_tools")]}}
        self.evidence = {"initial_scene_sha256": "s" * 64, "initial_observation_sha256": "o" * 64,
                         "trajectory_sha256": None, "initial_images": [], "common_context_sha256": "c" * 64}
        self.responses = [{"role": "assistant", "tool_calls": [
            {"function": {"name": "python", "arguments": "{bad JSON"}},
            {"function": {"name": "unknown_tool", "arguments": "{}"}}]},
            {"role": "assistant", "content": "cannot solve"}]
        self.audit = {"fake": False, "complete_valid": True, "valid_episodes": 20, "verified_pairs": 10,
                      "manifest_sha256": "manifest", "interfaces": {"cells": {"tokens": {"total_tokens": 123}},
                      "primitive_tools": {"tokens": {"total_tokens": 456}}}, "episodes": []}
        for task in module.TASKS:
            cell_id = f"{task}_s0_cells"
            folder = self.root / cell_id
            (folder / "runtime").mkdir(parents=True)
            (folder / "workspace").mkdir()
            result = {"status": "malformed", "environment_success": False,
                      "max_episode_steps": 500 if task == "ActiveTrack" else 50,
                      "protocol": {"feedback": "pure", "images": "on-demand", "tool_choice": "required",
                                   "nudges": 0, "model_reply_budget": 40,
                                   "budget_s": 1200 if task in ("NeedleRegrasp", "BiPegTransfer") else 600}}
            (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")
            (folder / "runtime/messages.json").write_text(json.dumps(self.responses), encoding="utf-8")
            evidence = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
                        for name in ("result.json", "runtime/messages.json")}
            row = {"cell_id": cell_id, "task": task, "seed": 0, "interface": "cells", "valid": True,
                "status": "malformed", "success": False, "evidence_sha256": evidence,
                "pair_evidence": copy.deepcopy(self.evidence), "tokens": {"total_tokens": 123},
                "counts": {"http_attempts": 2, "successful_model_replies": 2}}
            self.audit["episodes"].append(row)
            tool_row = copy.deepcopy(row)
            tool_row.update(cell_id=f"{task}_s0_primitive_tools", interface="primitive_tools")
            self.audit["episodes"].append(tool_row)
        self.save_manifest()
        self.audit_patch = patch("scripts.report_paired_suite.audit", return_value=self.audit)
        self.audit_patch.start()
        self.addCleanup(self.audit_patch.stop)

    def save_manifest(self):
        self.manifest["identity_sha256"] = module.digest(self.manifest["identity"])
        self.audit["manifest_sha256"] = self.manifest["identity_sha256"]
        (self.root / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def bundle(self):
        return module.extract_bundle(self.root)

    def test_all_failed_sources_are_retained_with_full_responses_and_separate_source_costs(self):
        bundle = self.bundle()
        module.verify(bundle)
        self.assertEqual(len(bundle["policies"]), 10)
        for policy in bundle["policies"].values():
            self.assertFalse(policy["source_environment_success"])
            self.assertEqual(policy["source_status"], "malformed")
            self.assertEqual(policy["responses"], self.responses)
            self.assertEqual(len(policy["source_message_sha256"]), 2)
        self.assertEqual(bundle["source_development_cost"]["selected_cells"]["tokens"]["total_tokens"], 123)
        self.assertEqual(bundle["source_development_cost"]["full_pilot_by_interface"]["primitive_tools"]["tokens"]["total_tokens"], 456)

    def test_fake_incomplete_or_nonzero_source_cohort_is_refused(self):
        for change in ("fake", "incomplete", "seed"):
            with self.subTest(change=change):
                manifest, audit = copy.deepcopy(self.manifest), copy.deepcopy(self.audit)
                if change == "fake": manifest["identity"]["config"]["fake"] = True
                if change == "incomplete": audit["complete_valid"] = False
                if change == "seed": manifest["identity"]["planned_cells"][0]["seed"] = 1
                with self.assertRaises(ValueError):
                    module.validate_source_cohort(manifest, audit)

    def test_source_environment_drift_refuses_freeze(self):
        self.manifest["identity"]["config"]["runtime_environment"] = {"python_version": "changed"}
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "environment"):
            self.bundle()

    def test_mutation_missing_task_and_runtime_drift_are_detected(self):
        bundle = self.bundle()
        changed = copy.deepcopy(bundle)
        changed["policies"]["NeedleReach"]["responses"][0]["tool_calls"][0]["function"]["arguments"] = "{}"
        with self.assertRaisesRegex(ValueError, "identity"):
            module.verify(changed)
        changed = copy.deepcopy(bundle)
        del changed["policies"]["NeedleReach"]
        changed["bundle_sha256"] = module.digest({k: v for k, v in changed.items() if k != "bundle_sha256"})
        with self.assertRaisesRegex(ValueError, "all ten"):
            module.verify(changed)
        with patch.object(module, "implementation_identity", return_value={"changed": True}):
            with self.assertRaisesRegex(ValueError, "drifted"):
                module.verify_runtime(bundle)

    def test_heldout_seed_is_refused_before_output_or_boot(self):
        out = self.root / "no-run"
        with self.assertRaisesRegex(ValueError, "development seeds"):
            episode.replay(self.bundle(), "NeedleReach", 1000, out)
        self.assertFalse(out.exists())

    def test_resigned_deleted_or_reordered_response_sequence_is_not_a_complete_source(self):
        bundle = self.bundle()
        for operation in ("delete", "reorder"):
            with self.subTest(operation=operation):
                changed = copy.deepcopy(bundle)
                policy = changed["policies"]["NeedleReach"]
                if operation == "delete":
                    policy["responses"].pop(0)
                else:
                    policy["responses"].reverse()
                policy["response_sequence_sha256"] = module.digest(policy["responses"])
                changed["bundle_sha256"] = module.digest({k: v for k, v in changed.items() if k != "bundle_sha256"})
                with self.assertRaisesRegex(ValueError, "full audited|message order"):
                    module.verify(changed)

    def test_resigned_source_outcome_and_execution_drift_are_refused(self):
        bundle = self.bundle()
        changes = {"feedback": "rich", "images": "none", "model_reply_budget": 100,
                   "max_episode_steps": 100, "online_budget_s": 1, "tool_choice": "auto", "nudges": 20}
        for key, value in changes.items():
            with self.subTest(key=key):
                changed = copy.deepcopy(bundle)
                changed["policies"]["NeedleReach"]["execution"][key] = value
                changed["bundle_sha256"] = module.digest({k: v for k, v in changed.items() if k != "bundle_sha256"})
                with self.assertRaisesRegex(ValueError, "conditions"):
                    module.verify(changed)
        changed = copy.deepcopy(bundle)
        changed["policies"]["NeedleReach"]["source_environment_success"] = True
        changed["bundle_sha256"] = module.digest({k: v for k, v in changed.items() if k != "bundle_sha256"})
        with self.assertRaisesRegex(ValueError, "outcome/evidence"):
            module.verify(changed)

    def test_source_read_after_audit_is_bound_to_the_audited_bytes(self):
        path = self.root / "NeedleReach_s0_cells/runtime/messages.json"
        path.write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "bytes changed after independent audit"):
            self.bundle()

    def test_native_replay_retains_bad_arguments_unknown_tools_and_final_batch_order(self):
        sys.path.insert(0, str(module.ROOT / "tests"))
        from test_paired_runtime import FakeRobot
        from pyrualean.hosts import surrol_native as host
        from pyrualean.prompt import TaskCard
        responses = [self.responses[0], {"role": "assistant", "tool_calls": [
            {"function": {"name": "finish", "arguments": '{"status":"stuck"}'}},
            {"function": {"name": "python", "arguments": '{"code":"robo.move(3)"}'}}]},
            {"role": "assistant", "tool_calls": [
                {"function": {"name": "python", "arguments": '{"code":"robo.move(99)"}'}}]}]
        path = self.root / "NeedleReach_s0_cells/runtime/messages.json"
        path.write_text(json.dumps(responses), encoding="utf-8")
        row = next(r for r in self.audit["episodes"] if r["cell_id"] == "NeedleReach_s0_cells")
        row["evidence_sha256"]["runtime/messages.json"] = hashlib.sha256(path.read_bytes()).hexdigest()
        row["counts"]["successful_model_replies"] = 3
        row["counts"]["http_attempts"] = 3
        bundle = self.bundle()
        policy = bundle["policies"]["NeedleReach"]
        robo = FakeRobot()
        robo._backend.close = lambda: None
        card = TaskCard(suite="surrol", task="NeedleReach", seed=0, task_language="reach",
                        object_names=[], max_env_steps=50, robot="surrol")
        with patch.object(host, "boot", return_value=(robo._backend, [])), \
             patch.object(host, "dump_card", return_value=card), \
             patch.object(host, "robot_cls_for", return_value=lambda backend: robo), \
             patch("repro.paired.scene.capture_initial_state", return_value=copy.deepcopy(self.evidence)):
            result = episode.replay(bundle, "NeedleReach", 0, self.root / "replay")
        self.assertIsNone(result["error"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["recorded_responses_consumed"], 2)
        self.assertEqual(robo.position, 3)
        self.assertEqual(result["evaluation_model_calls"], 0)
        self.assertEqual(result["network_requests"], 0)
        self.assertEqual(result["native_dispatch"]["total_tokens"], 0)
        self.assertEqual(result["development_stratum"], "seen_source_seed")
        self.assertEqual(result["offline_budget_s"], 120)
        self.assertEqual(result["online_source_budget_s"], 600)
        dispatch = [json.loads(line) for line in (self.root / "replay/dispatch.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["index"] for row in dispatch], [1, 2])
        self.assertEqual([row["source_response_sha256"] for row in dispatch],
                         [module.digest(message) for message in policy["responses"][:2]])
        self.assertTrue(all(row["usage"]["total_tokens"] == 0 for row in dispatch))
        self.assertEqual(result["source_development_cost_ref"], "bundle.source_development_cost")
        self.assertNotIn("source_development_cost", result)


if __name__ == "__main__":
    unittest.main()
