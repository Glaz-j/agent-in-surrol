"""Synthetic full state-machine runs; no provider, simulator or real artifact."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repro.repair import suite
from repro.repair.candidate import validate_candidate
from repro.repair.generation import SUBMIT_CANDIDATE_TOOL, TOOL_CHOICE


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")


class Synthetic:
    def __init__(self, root):
        self.root = root
        self.implementation = {"fixture": "unchanged"}
        policies = {task: {"task": task, "responses": [{"role": "assistant", "content": "untouched synthetic P0"}],
                    "execution": {"max_episode_steps": 50}} for task in suite.TASKS}
        self.bundle = {"policies": policies, "source_development_cost": {"fixture_tokens": 10}}
        self.bundle["bundle_sha256"] = suite.digest(self.bundle)
        self.bundle_bytes = json.dumps(self.bundle).encode()
        self.protocol = b"synthetic protocol fixture, not an empirical plan"
        self.cases = []
        self.sources = {}
        for task in suite.TASKS:
            for seed in range(40):
                initial = {"initial_scene_sha256": suite.digest([task, seed, "scene"]),
                    "initial_observation_sha256": suite.digest([task, seed, "obs"]),
                    "initial_images": [], "trajectory_sha256": None}
                row = {"task": task, "seed": seed, "rank": seed, "case_id": "c" + suite.digest([task, seed])[:15],
                    "policy_sha256": suite.digest(policies[task]), "environment_identity": "e" * 64,
                    "observation_identity": "f" * 64, "initial_identity": suite.digest(initial), "initial": initial,
                    "cohort": "original_source0" if seed == 0 else "original_dev1_9" if seed < 10 else "original_headroom10_39",
                    "artifact_ref": str(root / "synthetic-source" / f"{task}-{seed}"),
                    "artifact_sha256": suite.digest([task, seed, "synthetic-evidence"])}
                self.cases.append(row)
                self.sources[row["artifact_ref"]] = row
        self.banks = {task: {"cases": [r for r in self.cases if r["task"] == task]} for task in suite.TASKS}
        self.manifest = suite.make_manifest(self.bundle_bytes, self.cases, self.banks, {}, self.implementation,
                                           self.protocol, {}, fake=True)
        self.events, self.gen_calls, self.eval_calls, self.build_inputs = [], [], [], []
        self.generation_modes = {}
        self.block_branch = None
        self.raise_generation = False
        self.outer_timeout = False
        self.drift_after_generate = False
        self.audit_tamper = False
        self.hooks = suite.Hooks(self.select, self.feedback_loader, self.feedback_builder, self.prompt_builder,
            self.generate, self.evaluate, self.audit_generation, self.audit_episode, lambda: self.implementation)

    def select(self, task, method, round_index, bank, current_policy_sha256, snapshot, permutations):
        self.events.append(("select", task, method, round_index))
        by_id = {r["case_id"]: r for r in bank["cases"]}
        assert all(f["identity"]["policy_sha256"] == current_policy_sha256 for f in snapshot)
        failed = [f["identity"]["case_id"] for f in snapshot if not f["success"]]
        anchor = min(failed, key=lambda c: by_id[c]["rank"]) if failed else bank["cases"][0]["case_id"]
        regression = [r["case_id"] for r in bank["cases"] if r["rank"] < 4]
        selected = list(dict.fromkeys(regression + [anchor]))
        order = list(range(7 * round_index, 40)) + list(range(7 * round_index))
        for rank in order:
            case = bank["cases"][rank]["case_id"]
            if case not in selected: selected.append(case)
            if len(selected) == 7: break
        return {"selected_case_ids": selected, "regression_case_ids": regression, "anchor": anchor,
                "policy_sha256": current_policy_sha256, "snapshot_sha256": suite.digest(snapshot)}

    def feedback_loader(self, row, identity):
        return {"identity": identity, "success": row["environment_success"], "artifact_sha256": row["artifact_sha256"]}

    def feedback_builder(self, method, selection, feedbacks):
        return {"status": "ready", "model_payload": None if method == "B2" else [r["success"] for r in feedbacks],
                "host_metadata": {"selection_sha256": suite.digest(selection)}}

    def prompt_builder(self, value):
        self.build_inputs.append(copy.deepcopy(value))
        if self.block_branch == (value["task"], value["method"]):
            return {"blocked": True, "metadata": {"reason": "synthetic preflight"}}
        body = {"model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192,
            "messages": [{"role": "user", "content": "Synthetic fixture only"}],
            "tools": [SUBMIT_CANDIDATE_TOOL], "tool_choice": TOOL_CHOICE}
        return {"request_bytes": json.dumps(body).encode(), "metadata": {"fixture": True}}

    def generate(self, spec, env):
        self.gen_calls.append((copy.deepcopy(spec), dict(env)))
        sid = spec["operation_id"]
        self.events.append(("generate", sid))
        if self.raise_generation: raise RuntimeError("synthetic crash")
        context = spec["expected"]["context"]
        candidate = validate_candidate({"schema": "pyrua-surrol-repair-policy-v1", **context,
            "cells": [{"title": "synthetic " + sid.rsplit("_", 1)[1], "code": "pass"}],
            "finish": {"status": "stuck", "summary": "Synthetic non-executed policy"}})
        status, http_status = self.generation_modes.get(sid, ("valid_candidate", 200))
        result = {"valid": True, "status": status, "http_attempts": 1, "http_status": http_status,
            "candidate": candidate if status == "valid_candidate" else None,
            "tokens": None if status == "transport_error" else {"total_tokens": 124}, "artifact_sha256": suite.digest([sid, status])}
        write(Path(spec["artifact_dir"]) / "synthetic-generation.json", result)
        if self.drift_after_generate: self.implementation["fixture"] = "changed"
        return {"exit_code": 0 if status == "valid_candidate" else 2, "timed_out": False, "pid": 123, "wall_s": 0.1}

    def evaluate(self, spec, env):
        self.eval_calls.append((copy.deepcopy(spec), dict(env)))
        expected = spec["expected"]
        title = expected["candidate"]["cells"][0]["title"]
        success = expected["seed"] != 8 if title.endswith("r0") else True
        write(Path(spec["artifact_dir"]) / "synthetic-episode.json", {"success": success, "steps": 2})
        return {"exit_code": 0, "timed_out": self.outer_timeout, "pid": 456, "wall_s": 0.2}

    def audit_generation(self, ref, expected):
        assert expected["process"]["manifest_sha256"] == self.manifest["identity_sha256"]
        return json.loads((Path(ref) / "synthetic-generation.json").read_text(encoding="utf-8"))

    def audit_episode(self, ref, expected):
        if ref in self.sources:
            source = self.sources[ref]
            success, steps, artifact_hash = source["seed"] not in (4, 8), 1, source["artifact_sha256"]
        else:
            data_path = Path(ref) / "synthetic-episode.json"
            data = json.loads(data_path.read_text(encoding="utf-8"))
            success, steps, artifact_hash = data["success"], data["steps"], hashlib.sha256(data_path.read_bytes()).hexdigest()
        result = {**suite.cache_key(expected), "valid": True, "environment_success": success,
                  "native_status": "completed", "env_steps": steps, "wall_s": 0.1, "artifact_ref": ref,
                  "artifact_sha256": artifact_hash, "policy_violation": False}
        if self.audit_tamper: result["initial_identity"] = "0" * 64
        return result

    def run(self, resume=False, label="campaign"):
        return suite.run_campaign(self.root / label, self.manifest, self.bundle_bytes, self.protocol, self.hooks, resume=resume)


class RepairSuiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="repair-suite-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fake = Synthetic(self.root)

    def test_complete_thirty_slots_and_720_final_denominator_reuse_full_identity(self):
        summary = self.fake.run()
        self.assertIsNone(summary["stop"], summary["stop"])
        self.assertTrue(summary["complete"])
        self.assertTrue(summary["fake"])
        self.assertEqual(summary["terminal_generation_slots"], 30)
        self.assertEqual(summary["recorded_logical_slots"], 1260)
        self.assertEqual(summary["audited_final_slots"], 720)
        self.assertEqual(summary["observed_final_successes"], 714)
        self.assertEqual(summary["http_attempts"], 30)
        self.assertEqual(len(self.fake.gen_calls), 30)
        self.assertEqual(summary["new_physical_executions"], len(self.fake.eval_calls))
        self.assertLess(len(self.fake.eval_calls), 420 + 720)
        self.assertEqual(summary["unique_physical_artifacts"], 120 + len(self.fake.eval_calls))
        self.assertGreater(summary["reused_logical_slots"], 720)
        self.assertEqual(summary["source_development_cost"], {"fixture_tokens": 10})
        for spec, _ in self.fake.gen_calls: self.assertEqual(spec["outer_timeout_s"], 930)
        for spec, _ in self.fake.eval_calls:
            self.assertEqual(spec["outer_timeout_s"], 150)
            self.assertIn("--expected-implementation", spec["command"])
            self.assertIn("--ancestors", spec["command"])
        # B2's generator remains P0 even after its r0 candidate is accepted.
        for value in self.fake.build_inputs:
            task, method = value["task"], value["method"]
            if method == "B2":
                self.assertEqual(value["generation_parent"]["kind"], "p0")
                self.assertIsNone(value["feedback_package"])
                self.assertEqual(value["generation_context"]["parent_policy_sha256"], suite.digest(self.fake.bundle["policies"][task]))
            elif value["round_index"] == 1:
                self.assertEqual(value["generation_parent"]["kind"], "candidate")
        for slot in self.fake.manifest["identity"]["slots"]:
            select = ("select", slot["task"], slot["method"], slot["round_index"])
            self.assertLess(self.fake.events.index(select), self.fake.events.index(("generate", slot["slot_id"])))

    def test_resume_reaudits_then_skips_trusted_processes_without_changing_reuse_history(self):
        first = self.fake.run()
        calls = len(self.fake.gen_calls), len(self.fake.eval_calls)
        logical = {str(p.relative_to(self.root)): p.read_bytes() for p in (self.root / "campaign/logical").rglob("*.json")}
        second = self.fake.run(resume=True)
        self.assertIsNone(second["stop"], second["stop"])
        self.assertTrue(second["complete"])
        self.assertEqual(calls, (len(self.fake.gen_calls), len(self.fake.eval_calls)))
        self.assertEqual(first["reused_logical_slots"], second["reused_logical_slots"])
        self.assertEqual(logical, {str(p.relative_to(self.root)): p.read_bytes() for p in (self.root / "campaign/logical").rglob("*.json")})
        self.fake.audit_tamper = True
        third = self.fake.run(resume=True)
        self.assertEqual(third["stop"]["reason"], "episode_identity_mismatch")
        self.assertEqual(calls, (len(self.fake.gen_calls), len(self.fake.eval_calls)))

    def test_slot_order_round_rotation_and_two_per_branch(self):
        plan = suite.slot_plan()
        self.assertEqual(len(plan), 30)
        self.assertEqual([p["method"] for p in plan[:5]], list(suite.METHODS))
        self.assertEqual([p["method"] for p in plan[5:10]], ["B3", "B4", "C1", "A1", "B2"])
        self.assertTrue(all(row["round_index"] == 0 for row in plan[:15]))
        self.assertEqual([p["method"] for p in plan[15:20]], ["B3", "B4", "C1", "A1", "B2"])
        for task in suite.TASKS:
            for method in suite.METHODS:
                self.assertEqual(sum(p["task"] == task and p["method"] == method for p in plan), 2)

    def test_invalid_candidate_consumes_slot_and_retains_fourteen_logical_positions(self):
        first = suite.slot_plan()[0]["slot_id"]
        self.fake.generation_modes[first] = ("invalid_candidate", 200)
        summary = self.fake.run()
        self.assertTrue(summary["complete"], summary["stop"])
        self.assertEqual(len(self.fake.gen_calls), 30)
        self.assertEqual(summary["not_dispatched_slots"], 7)
        self.assertEqual(summary["known_generation_total_tokens"], 30 * 124)
        self.assertEqual(summary["recorded_logical_slots"], 1260)

    def test_retryable_transport_and_http_statuses_never_retry_same_slot(self):
        plan = suite.slot_plan()
        self.fake.generation_modes[plan[0]["slot_id"]] = ("transport_error", None)
        self.fake.generation_modes[plan[1]["slot_id"]] = ("http_error", 429)
        self.fake.generation_modes[plan[2]["slot_id"]] = ("http_error", 503)
        summary = self.fake.run()
        self.assertTrue(summary["complete"], summary["stop"])
        self.assertEqual(len(self.fake.gen_calls), 30)
        self.assertEqual(len({call[0]["operation_id"] for call in self.fake.gen_calls}), 30)
        self.assertEqual(summary["not_dispatched_slots"], 21)
        self.assertEqual(summary["unknown_generation_cost_records"], 1)
        self.assertFalse(summary["costs_complete"])

    def test_integrity_and_configuration_errors_stop_campaign_with_missing_final_slots(self):
        for index, (status, http) in enumerate((("integrity_error", 200), ("http_error", 401), ("http_error", 404), ("http_error", 201))):
            with self.subTest(status=status, http=http):
                fake = Synthetic(self.root / str(index))
                fake.generation_modes[suite.slot_plan()[0]["slot_id"]] = (status, http)
                summary = fake.run()
                self.assertEqual(len(fake.gen_calls), 1)
                self.assertEqual(summary["terminal_generation_slots"], 1)
                self.assertEqual(summary["planned_final_slots"], 720)
                self.assertEqual(summary["audited_final_slots"], 0)
                self.assertGreater(summary["missing_logical_slots"], 0)
                self.assertFalse(summary["complete"])
                self.assertIsNotNone(summary["stop"])

    def test_unknown_process_never_retried_and_cost_not_implied_zero(self):
        self.fake.raise_generation = True
        first = self.fake.run()
        self.assertEqual(first["stop"]["reason"], "unknown_process")
        self.assertEqual(first["generation_launch_intents"], 1)
        self.assertFalse(first["generation_attempt_accounting_complete"])
        self.fake.raise_generation = False
        second = self.fake.run(resume=True)
        self.assertEqual(len(self.fake.gen_calls), 1)
        self.assertFalse(second["complete"])

    def test_failed_independent_audit_keeps_unknown_counts_without_crashing_summary(self):
        self.fake.hooks.audit_generation = lambda ref, expected: {
            "valid": False, "status": "incomplete_or_invalid", "http_attempts": None, "tokens": None}
        summary = self.fake.run()
        self.assertEqual(summary["stop"]["reason"], "generation_audit_invalid")
        self.assertEqual(len(self.fake.gen_calls), 1)
        self.assertEqual(summary["unknown_http_attempt_records"], 1)
        self.assertEqual(summary["unknown_generation_cost_records"], 1)
        self.assertFalse(summary["generation_attempt_accounting_complete"])

    def test_input_preflight_blocks_only_branch_without_spending_its_generation_slots(self):
        self.fake.block_branch = (suite.TASKS[0], "B2")
        summary = self.fake.run()
        self.assertTrue(summary["complete"], summary["stop"])
        self.assertEqual(len(self.fake.gen_calls), 28)
        self.assertEqual(summary["not_dispatched_slots"], 21)
        self.assertEqual(summary["planned_generation_slots"], 30)

    def test_outer_evaluation_timeout_is_unknown_not_policy_failure(self):
        self.fake.outer_timeout = True
        summary = self.fake.run()
        self.assertEqual(summary["stop"]["reason"], "unknown_or_outer_timeout")
        self.assertEqual(len(self.fake.gen_calls), 1)
        self.assertEqual(len(self.fake.eval_calls), 1)
        self.assertEqual(summary["outer_timeout_physical_processes"], 1)
        self.assertFalse(summary["physical_env_steps_complete"])
        self.assertEqual(summary["audited_final_slots"], 0)

    def test_impl_drift_or_bootstrap_identity_failure_prevents_further_launches(self):
        self.fake.drift_after_generate = True
        summary = self.fake.run()
        self.assertEqual(summary["stop"]["reason"], "implementation_or_environment_drift")
        self.assertEqual(len(self.fake.gen_calls), 1)
        self.assertEqual(len(self.fake.eval_calls), 0)
        other = Synthetic(self.root / "other")
        other.audit_tamper = True
        summary = other.run()
        self.assertEqual(summary["stop"]["reason"], "episode_identity_mismatch")
        self.assertFalse(other.gen_calls)

    def test_manifest_rejects_confirmation_refs_duplicate_case_and_production_unfrozen(self):
        for kind in ("confirmation", "duplicate"):
            cases = copy.deepcopy(self.fake.cases)
            if kind == "confirmation": cases[0]["cohort"] = "confirmation"
            else: cases[1] = copy.deepcopy(cases[0])
            with self.subTest(kind=kind), self.assertRaises(suite.CampaignStop):
                suite.make_manifest(self.fake.bundle_bytes, cases, self.fake.banks, {}, self.fake.implementation,
                                    self.fake.protocol, {}, fake=True)
        with patch("repro.offline.bundle.verify_runtime"), self.assertRaises(suite.CampaignStop):
            suite.make_manifest(self.fake.bundle_bytes, self.fake.cases, self.fake.banks, {}, self.fake.implementation,
                                self.fake.protocol, {}, fake=False)

    def test_environment_credentials_only_reach_generation_child(self):
        original = {"PATH": "safe", "OPENAI_API_KEY": "provider-secret", "CUSTOM_BRIDGE": "selected-secret",
                    "HTTP_PROXY": "secret-proxy", "AWS_SECRET_ACCESS_KEY": "other-secret", "LANG": "C"}
        policy = suite.child_environment("evaluation", "CUSTOM_BRIDGE", original)
        generation = suite.child_environment("generation", "CUSTOM_BRIDGE", original)
        self.assertEqual(policy, {"PATH": "safe", "LANG": "C"})
        self.assertEqual(generation, dict(policy, CUSTOM_BRIDGE="selected-secret"))

    def test_request_credential_is_refused_before_suite_archives_raw_bytes(self):
        secret = "synthetic-private-key-never-write"
        original = self.fake.hooks.prompt_builder
        def bad_prompt(value):
            prompt = original(value)
            body = json.loads(prompt["request_bytes"])
            body["messages"][0]["content"] = secret
            prompt["request_bytes"] = json.dumps(body).encode()
            return prompt
        self.fake.hooks.prompt_builder = bad_prompt
        with patch.dict("os.environ", {"OPENAI_API_KEY": secret}):
            summary = self.fake.run()
        self.assertEqual(summary["stop"]["reason"], "credential_in_frozen_request")
        self.assertFalse(self.fake.gen_calls)
        self.assertEqual(summary["http_attempts"], 0)
        self.assertTrue(list((self.root / "campaign/slots").glob("*/request.redacted.json")))
        self.assertFalse(list((self.root / "campaign/slots").glob("*/request.body.json")))
        for path in (self.root / "campaign").rglob("*.json"):
            self.assertNotIn(secret.encode(), path.read_bytes())

    def test_cache_requires_full_policy_and_initial_environment_identity(self):
        case = self.fake.cases[0]
        original = suite.digest(suite.cache_key(case))
        for name in ("policy_sha256", "initial_identity", "environment_identity", "observation_identity"):
            changed = dict(case, **{name: "0" * 64})
            self.assertNotEqual(original, suite.digest(suite.cache_key(changed)))

    def test_kernel_lock_refuses_second_campaign_owner(self):
        out = self.root / "locked"
        out.mkdir()
        with suite.suite_lock(out), self.assertRaises(Exception):
            suite.run_campaign(out, self.fake.manifest, self.fake.bundle_bytes, self.fake.protocol, self.fake.hooks)
        self.assertFalse(self.fake.gen_calls)


class GateTests(unittest.TestCase):
    def rows(self):
        parents = [{"case_id": str(i), "seed": i, "task": "PegTransfer", "valid": True,
            "environment_success": i != 4, "native_status": "completed", "env_steps": 10,
            "policy_sha256": "p", "environment_identity": "e", "observation_identity": "o",
            "initial_identity": str(i), "policy_violation": False} for i in range(7)]
        candidates = copy.deepcopy(parents)
        for row in candidates: row["policy_sha256"] = "c"
        candidates[4]["environment_success"] = True
        return parents, candidates

    def test_strict_gain_pairing_and_regression_with_exception_success_preserved(self):
        parents, candidates = self.rows()
        candidates[4].update(native_status="timeout", policy_exception="ValueError")
        self.assertTrue(suite.gate(parents, candidates, ["0", "1", "2", "3"])["accepted"])
        candidates[0]["environment_success"] = False
        result = suite.gate(parents, candidates, ["0", "1", "2", "3"])
        self.assertTrue(result["valid"])
        self.assertFalse(result["accepted"])
        self.assertIn("regression_in_R", result["reasons"])
        parents, candidates = self.rows()
        candidates[2]["initial_identity"] = "changed"
        self.assertFalse(suite.gate(parents, candidates, ["0", "1", "2", "3"])["valid"])
        parents, candidates = self.rows()
        candidates[4]["access_violation"] = True
        self.assertFalse(suite.gate(parents, candidates, ["0", "1", "2", "3"])["valid"])


if __name__ == "__main__":
    unittest.main()
