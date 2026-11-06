"""Immutable v2 repair state machine with injected, independently audited I/O.

This module contains no prompts, feedback parser or raw-artifact auditor. The
production entry point must freeze those implementations and supply Hooks.
Synthetic manifests are explicitly distinct from empirical experiments.
"""
from __future__ import annotations

from dataclasses import dataclass
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Callable

from . import ROOT
from .candidate import validate_candidate, verify_source_parent
from .identity import digest, implementation_identity
from .generation import validate_request, MAX_REQUEST_BYTES, MAX_RESPONSE_BYTES, _body_has_secret
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process

TASKS = ("BiPegTransfer", "NeedleRegrasp", "PegTransfer")
METHODS = ("B2", "B3", "B4", "C1", "A1")
SCHEMA = "pyrua-surrol-repair-suite-v2"
KEY_FIELDS = ("task", "seed", "case_id", "policy_sha256", "environment_identity", "observation_identity", "initial_identity")
GENERATION_STATUSES = {"valid_candidate", "invalid_candidate", "integrity_error", "http_error", "transport_error",
                       "request_rejected", "generation_error", "interrupted"}


class CampaignStop(RuntimeError):
    def __init__(self, reason, operation=None):
        super().__init__(reason)
        self.reason, self.operation = reason, operation


@dataclass
class Hooks:
    select: Callable
    feedback_loader: Callable
    feedback_builder: Callable
    prompt_builder: Callable
    generate: Callable
    evaluate: Callable
    audit_generation: Callable
    audit_episode: Callable
    identity_provider: Callable = implementation_identity


def _need(condition, reason):
    if not condition:
        raise CampaignStop(reason)


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")


def _freeze(path, value):
    if Path(path).exists():
        _need(_read(path) == value, "immutable_artifact_changed")
    else:
        _write(path, value)


def _freeze_bytes(path, raw):
    path = Path(path)
    if path.exists():
        _need(path.read_bytes() == raw, "immutable_bytes_changed")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(raw)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _is_sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def slot_plan():
    rows = []
    for round_index in range(2):
        for task_index, task in enumerate(TASKS):
            shift = (task_index + round_index) % len(METHODS)
            for method in METHODS[shift:] + METHODS[:shift]:
                rows.append({"slot_id": f"{task}_{method}_r{round_index}", "index": len(rows),
                             "task": task, "method": method, "round_index": round_index})
    return rows


def cache_key(identity):
    return {key: identity[key] for key in KEY_FIELDS}


def make_manifest(bundle_bytes: bytes, bootstrap: list[dict], banks: dict, permutations: dict,
                  implementation: dict, protocol_bytes: bytes, component_hashes: dict, *, fake=True,
                  task_contexts=None, confirmation=None, credential_env="OPENAI_API_KEY"):
    """Pure plan constructor. This task uses only synthetic (fake=True) inputs.

    Production callers must first independently audit the fixed 120 original
    attempts and confirmation report. Each eligible ref is immutable, never
    selected by its success, step count or response length.
    """
    bundle = json.loads(bundle_bytes.decode("utf-8"))
    _need(bundle["bundle_sha256"] == digest({k: v for k, v in bundle.items() if k != "bundle_sha256"}), "invalid_bundle_hash")
    expected_pairs = {(task, seed) for task in TASKS for seed in range(40)}
    _need(len(bootstrap) == 120 and {(r["task"], r["seed"]) for r in bootstrap} == expected_pairs,
          "bootstrap_must_be_exact_120_cases")
    _need(len({r["case_id"] for r in bootstrap}) == 120, "opaque_case_ids_must_be_unique")
    for row in bootstrap:
        seed, task = row["seed"], row["task"]
        _need(type(seed) is int and row["rank"] == seed and type(row["case_id"]) is str, "invalid_case_rank")
        cohort = "original_source0" if seed == 0 else "original_dev1_9" if seed < 10 else "original_headroom10_39"
        _need(row["cohort"] == cohort, "confirmation_or_nonoriginal_bootstrap_ref")
        _need(row["policy_sha256"] == digest(bundle["policies"][task]), "bootstrap_policy_is_not_full_P0")
        _need(row["initial_identity"] == digest(row["initial"]), "initial_identity_mismatch")
        for key in ("policy_sha256", "environment_identity", "observation_identity", "initial_identity", "artifact_sha256"):
            _need(_is_sha(row[key]), "invalid_bootstrap_hash")
        _need(type(row["artifact_ref"]) is str and row["artifact_ref"], "missing_original_artifact_ref")
    _need(set(banks) == set(TASKS), "missing_frozen_selection_bank")
    _need(type(fake) is bool, "fake_flag_must_be_explicit")
    _need(type(credential_env) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", credential_env), "invalid_credential_env_name")
    if not fake:
        from repro.offline.bundle import verify_runtime
        verify_runtime(bundle)
        _need(set(component_hashes) >= {"prompts", "feedback", "selection", "audit"}, "production_modules_not_frozen")
        for name in ("prompts", "feedback", "selection", "audit"):
            source = ROOT / "repro" / "repair" / f"{name}.py"
            _need(source.is_file() and _sha(source.read_bytes()) == component_hashes[name], "production_component_drift")
        _need(confirmation and confirmation.get("complete_valid") is True and confirmation.get("verified_cases") == 3,
              "stable_failure_confirmation_not_bound")
        _need(task_contexts and set(task_contexts) == set(TASKS), "task_contexts_not_frozen")
    config = {"fake": fake, "base_url": "http://127.0.0.1:18317/v1", "credential_env": credential_env,
        "model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192,
        "generation_attempts_per_branch": 2, "automatic_retries": 0, "generation_timeout_s": 900,
        "generation_outer_timeout_s": 930, "offline_budget_s": 120, "episode_outer_timeout_s": 150,
        "max_episode_steps": 50, "max_request_bytes": MAX_REQUEST_BYTES, "max_response_bytes": MAX_RESPONSE_BYTES,
        "planned_bootstrap_slots": 120, "planned_search_slots": 420, "planned_final_slots": 720,
        "planned_generation_slots": 30, "planned_rollout_slots": 1260, "confirmation_repeat_slots": 3,
        "python_executable": implementation.get("frozen_dependencies", {}).get("environment", {}).get("python_executable", sys.executable)}
    identity = {"config": config, "slots": slot_plan(), "bootstrap": bootstrap, "banks": banks,
        "permutations": permutations, "implementation": implementation, "component_hashes": component_hashes,
        "bundle_sha256": bundle["bundle_sha256"], "bundle_file_sha256": _sha(bundle_bytes),
        "protocol_sha256": _sha(protocol_bytes), "task_contexts": task_contexts or {}, "confirmation": confirmation,
        "stop_mapping": {"integrity_error": "campaign", "request_rejected": "campaign", "generation_error": "campaign",
            "interrupted": "campaign", "input_preflight_blocked": "branch", "unknown_process": "campaign",
            "transport_error": "consume_slot", "invalid_candidate": "consume_slot",
            "http_429_5xx": "consume_slot", "http_other_non200": "campaign"}}
    identity = copy.deepcopy(identity)
    return {"schema": SCHEMA, "experiment_kind": "synthetic_state_machine" if fake else "development_repair",
            "identity": identity, "identity_sha256": digest(identity)}


def child_environment(kind, credential_env, original=None):
    """Only the generation child receives the selected credential variable."""
    original = dict(os.environ if original is None else original)
    safe = {key: value for key, value in original.items() if key != credential_env and not re.search(
        r"API.?KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|AUTH|PROXY", key, re.I)
        and not key.upper().startswith(("OPENAI_", "ANTHROPIC_", "GEMINI_", "DEEPSEEK_"))}
    if kind == "generation" and credential_env in original:
        safe[credential_env] = original[credential_env]
    return safe


def run_spec(spec, env):
    """Production hook; never used implicitly by a synthetic campaign."""
    return run_process(spec["command"], cwd=Path(spec["cwd"]), log_path=Path(spec["log_path"]),
                       timeout_s=spec["outer_timeout_s"], env=env)


def gate(parent_rows, candidate_rows, regression_case_ids):
    """Seven independently audited pairs; ordinary Python errors do not rescore success."""
    result = {"valid": False, "accepted": False, "reasons": [], "parent_successes": None,
              "candidate_successes": None, "repairs": [], "regressions": []}
    if len(parent_rows) != 7 or len(candidate_rows) != 7:
        result["reasons"] = ["requires_seven_pairs"]
        return result
    parents = {r["case_id"]: r for r in parent_rows}
    candidates = {r["case_id"]: r for r in candidate_rows}
    if len(parents) != 7 or set(parents) != set(candidates) or len(set(regression_case_ids)) != 4 \
            or not set(regression_case_ids) <= set(parents):
        result["reasons"] = ["case_set_mismatch"]
        return result
    for case, parent in parents.items():
        candidate = candidates[case]
        for row in (parent, candidate):
            if row.get("valid") is not True or type(row.get("environment_success")) is not bool \
                    or row.get("policy_violation") or row.get("access_violation") \
                    or type(row.get("env_steps")) is not int or not 0 <= row["env_steps"] <= 50:
                result["reasons"] = ["invalid_evidence_or_access_violation"]
                return result
        if any(parent.get(key) != candidate.get(key) for key in KEY_FIELDS if key != "policy_sha256"):
            result["reasons"] = ["pair_identity_mismatch"]
            return result
        if not parent["environment_success"] and candidate["environment_success"]:
            result["repairs"].append(case)
        if parent["environment_success"] and not candidate["environment_success"]:
            result["regressions"].append(case)
    before = sum(r["environment_success"] for r in parents.values())
    after = sum(r["environment_success"] for r in candidates.values())
    reasons = []
    if set(result["regressions"]) & set(regression_case_ids): reasons.append("regression_in_R")
    if after <= before: reasons.append("no_strict_success_gain")
    if not result["repairs"]: reasons.append("no_failure_to_success")
    result.update(valid=True, accepted=not reasons, reasons=reasons, parent_successes=before, candidate_successes=after)
    return result


def generation_disposition(row):
    _need(row.get("valid") is True and row.get("status") in GENERATION_STATUSES, "generation_audit_invalid")
    status = row["status"]
    if status == "valid_candidate": return "candidate"
    if status in {"invalid_candidate", "transport_error"}: return "consume_slot"
    if status == "http_error" and (row.get("http_status") == 429 or
            type(row.get("http_status")) is int and 500 <= row["http_status"] <= 599):
        return "consume_slot"
    return "campaign_stop"


class _Campaign:
    def __init__(self, out, manifest, bundle_bytes, protocol_bytes, hooks, repo):
        self.out, self.manifest, self.hooks, self.repo = Path(out), manifest, hooks, Path(repo)
        self.identity, self.mhash = manifest["identity"], manifest["identity_sha256"]
        self.config = self.identity["config"]
        self.bundle_bytes, self.protocol_bytes = bundle_bytes, protocol_bytes
        self.bundle = json.loads(bundle_bytes.decode("utf-8"))
        self.cases = {r["case_id"]: r for r in self.identity["bootstrap"]}
        self.cache, self.policies = {}, {}
        self.logical_records = {r["logical_id"]: r for r in (_read(p) for p in (self.out / "logical").rglob("*.json"))}
        self.physical_records = {r["cache_key_sha256"]: r for r in (_read(p) for p in (self.out / "physical").glob("*.json"))}
        self.process_records = {str(p.parent): _read(p) for p in (self.out / "operations").glob("*/*/process.json")}
        self.execution_records = {str(p.parent): _read(p) for p in (self.out / "operations").glob("*/*/execution.json")}
        self.incumbents = {(task, method): digest(self.bundle["policies"][task]) for task in TASKS for method in METHODS}

    def check(self):
        _need(self.manifest["schema"] == SCHEMA and digest(self.identity) == self.mhash, "invalid_manifest")
        _need(self.hooks.identity_provider() == self.identity["implementation"], "implementation_or_environment_drift")
        _need(_sha(self.bundle_bytes) == self.identity["bundle_file_sha256"] and _sha(self.protocol_bytes) == self.identity["protocol_sha256"],
              "source_or_protocol_drift")
        for path, expected in (("source_bundle.json", self.bundle_bytes), ("protocol.txt", self.protocol_bytes)):
            if (self.out / path).exists(): _need((self.out / path).read_bytes() == expected, "frozen_source_copy_drift")
        if (self.out / "manifest.json").exists():
            _need(_read(self.out / "manifest.json") == self.manifest, "manifest_changed_during_campaign")
        if (self.out / "implementation.json").exists():
            _need(_read(self.out / "implementation.json") == self.identity["implementation"], "implementation_copy_drift")

    def freeze(self, resume):
        self.check()
        if (self.out / "manifest.json").exists():
            _need(resume and _read(self.out / "manifest.json") == self.manifest, "resume_manifest_mismatch")
        else:
            _need(not any(p.name != ".suite.lock" for p in self.out.iterdir()), "nonempty_output_without_manifest")
            _write(self.out / "manifest.json", self.manifest)
        _freeze_bytes(self.out / "source_bundle.json", self.bundle_bytes)
        _freeze_bytes(self.out / "protocol.txt", self.protocol_bytes)
        _freeze(self.out / "implementation.json", self.identity["implementation"])

    def stop(self, reason, operation=None):
        path = self.out / "stop.json"
        if not path.exists(): _write(path, {"manifest_sha256": self.mhash, "reason": reason, "operation": operation})

    def expected(self, case, policy_hash):
        is_p0 = policy_hash == digest(self.bundle["policies"][case["task"]])
        policy = self.policies.get(policy_hash)
        return {**cache_key(dict(case, policy_sha256=policy_hash)), "kind": "bootstrap" if is_p0 else "candidate",
            "initial": case["initial"], "source_bundle_sha256": self.bundle["bundle_sha256"],
            "source_policy": self.bundle["policies"][case["task"]], "source_protocol_kind": "offline" if is_p0 else "repair",
            "implementation": self.identity["implementation"], "implementation_sha256": digest(self.identity["implementation"]),
            "candidate": policy["candidate"] if policy else None, "ancestors": policy["ancestors"] if policy else [],
            "max_episode_steps": 50, "offline_budget_s": 120, "eligible_ref": case if is_p0 else None}

    def checked_row(self, ref, expected):
        row = self.hooks.audit_episode(ref, expected)
        _need(type(row) is dict and row.get("valid") is True, "episode_audit_invalid")
        _need(all(row.get(k) == expected[k] for k in KEY_FIELDS), "episode_identity_mismatch")
        _need(type(row.get("environment_success")) is bool and type(row.get("env_steps")) is int
              and 0 <= row["env_steps"] <= 50 and row.get("native_status") in {"completed", "timeout", "malformed"},
              "episode_verdict_or_budget_invalid")
        _need(_is_sha(row.get("artifact_sha256")) and row.get("artifact_ref") == str(ref), "missing_episode_artifact_identity")
        return row

    def register(self, expected, row, origin, owner, *, existing=False):
        key = digest(cache_key(expected))
        record = {"cache_key": cache_key(expected), "cache_key_sha256": key, "expected": expected,
            "audit": row, "origin_slot_index": origin, "owner_logical_slot": owner,
            "physical_ref": str(row["artifact_ref"]), "physical_sha256": row["artifact_sha256"]}
        if key in self.cache:
            _need(self.cache[key]["audit"] == row and self.cache[key]["physical_ref"] == str(row["artifact_ref"]), "same_key_conflicting_artifacts")
            return self.cache[key]
        if not existing: _freeze(self.out / "physical" / f"{key}.json", record)
        self.cache[key] = record
        self.physical_records[key] = record
        return record

    def bootstrap(self):
        # Reaudit physical refs on resume. A serialized valid=true flag is not
        # a replacement for the independent evidence verifier.
        for case in self.identity["bootstrap"]:
            expected = self.expected(case, case["policy_sha256"])
            row = self.checked_row(case["artifact_ref"], expected)
            _need(row["artifact_sha256"] == case["artifact_sha256"], "eligible_bootstrap_artifact_changed")
            physical = self.register(expected, row, -1, "external_bootstrap")
            self.logical(f"bootstrap/{case['case_id']}", physical, True)
        for path in sorted((self.out / "policies").glob("*.json")):
            candidate = validate_candidate(_read(path))
            ancestors = _read(self.out / "ancestors" / path.name)
            verify_source_parent(candidate, self.bundle, ancestors)
            _need(path.stem == candidate["candidate_sha256"], "policy_file_identity_changed")
            self.policies[path.stem] = {"candidate": candidate, "ancestors": ancestors}
        for path in sorted((self.out / "physical").glob("*.json")):
            record = _read(path)
            if record["cache_key_sha256"] in self.cache: continue
            expected = record["expected"]
            _need(digest(cache_key(expected)) == record["cache_key_sha256"] == path.stem, "physical_cache_identity_invalid")
            row = self.checked_row(record["physical_ref"], expected)
            _need(row == record["audit"], "physical_evidence_changed")
            self.register(expected, row, record["origin_slot_index"], record["owner_logical_slot"], existing=True)
        failures = [case for case in self.identity["bootstrap"]
                    if not self.cache[digest(cache_key(case))]["audit"]["environment_success"]]
        _need(len(failures) >= 3 and 120 - len(failures) < 0.99 * 120, "insufficient_headroom")
        confirmation = self.identity.get("confirmation")
        if confirmation and "case_ids" in confirmation:
            failures.sort(key=lambda row: (TASKS.index(row["task"]), row["rank"]))
            _need(confirmation["case_ids"] == [case["case_id"] for case in failures[:3]], "confirmation_selection_mismatch")

    def logical(self, logical_id, physical=None, reused=None, reason=None):
        row = {"logical_id": logical_id, "manifest_sha256": self.mhash,
            "state": "audited" if physical else "not_dispatched", "reused": reused if physical else None,
            "physical_ref": physical["physical_ref"] if physical else None,
            "physical_sha256": physical["physical_sha256"] if physical else None,
            "cache_key_sha256": physical["cache_key_sha256"] if physical else None,
            "environment_success": physical["audit"]["environment_success"] if physical else None,
            "reason": reason}
        path = self.out / "logical" / (logical_id + ".json")
        if path.exists():
            old = _read(path)
            # Original execution versus reuse is historical, not reclassified
            # when the same attempt is inspected again after resume.
            row["reused"] = old["reused"]
        _freeze(path, row)
        self.logical_records[logical_id] = row

    def operation(self, kind, operation_id, command, expected, runner):
        self.check()
        folder = self.out / "operations" / kind / operation_id
        artifact = folder / "artifact"
        timeout = 930 if kind == "generation" else 150
        spec = {"kind": kind, "operation_id": operation_id, "command": command,
            "cwd": str(self.repo), "log_path": str(folder / "process.log"), "artifact_dir": str(artifact),
            "outer_timeout_s": timeout, "expected": expected}
        # request_bytes belong in their immutable body file, not a JSON spec.
        serializable = {k: v for k, v in spec.items() if k != "expected"}
        serializable["expected_sha256"] = digest({k: v for k, v in expected.items() if k != "request_bytes"})
        claim = {"manifest_sha256": self.mhash, "spec_sha256": digest(serializable), "spec": serializable}
        execution_path = folder / "execution.json"
        if folder.exists() and any(folder.iterdir()):
            _need((folder / "process.json").exists() and _read(folder / "process.json") == claim, "unknown_process")
            _need(execution_path.exists(), "unknown_process")
        else:
            if kind == "generation":
                request_path = Path(command[command.index("--request") + 1])
                _need(request_path.read_bytes() == expected["request_bytes"], "frozen_request_changed_before_launch")
            _write(folder / "process.json", claim)
            self.process_records[str(folder)] = claim
            try:
                execution = runner(spec, child_environment(kind, self.config["credential_env"]))
            except BaseException as exc:
                raise CampaignStop("unknown_process", operation_id) from exc
            _write(execution_path, {"manifest_sha256": self.mhash, "operation_id": operation_id, **execution})
        execution = _read(execution_path)
        self.execution_records[str(folder)] = execution
        _need(execution.get("manifest_sha256") == self.mhash and execution.get("operation_id") == operation_id
              and type(execution.get("exit_code")) is int and execution.get("timed_out") is False,
              "unknown_or_outer_timeout")
        return artifact, dict(expected, execution=execution, process=claim)

    def rollout(self, logical_id, case, policy_hash, slot_index):
        expected = self.expected(case, policy_hash)
        key = digest(cache_key(expected))
        if key in self.cache:
            physical = self.cache[key]
            _need(self.checked_row(physical["physical_ref"], physical["expected"]) == physical["audit"],
                  "cached_artifact_changed_before_reuse")
            self.logical(logical_id, physical, physical["owner_logical_slot"] != logical_id)
            return physical["audit"]
        _need(expected["kind"] != "bootstrap", "P0_missing_from_audited_bank")
        folder = self.out / "operations" / "evaluation" / key
        command = [self.config["python_executable"], "-m", "repro.repair.episode",
            "--candidate", str(self.out / "policies" / f"{policy_hash}.json"),
            "--ancestors", str(self.out / "ancestors" / f"{policy_hash}.json"),
            "--bundle", str(self.out / "source_bundle.json"), "--seed", str(case["seed"]),
            "--out", str(folder / "artifact"), "--expected-implementation", str(self.out / "implementation.json"), "--run"]
        artifact, expected = self.operation("evaluation", key, command, expected, self.hooks.evaluate)
        row = self.checked_row(str(artifact), expected)
        physical = self.register(expected, row, slot_index, logical_id)
        self.logical(logical_id, physical, False)
        return row

    def feedback(self, physical):
        row = physical["audit"]
        _need(self.checked_row(physical["physical_ref"], physical["expected"]) == row,
              "cached_artifact_changed_before_feedback")
        identity = {key: row[key] for key in ("task", "policy_sha256", "case_id", "environment_identity", "initial_identity")}
        feedback = self.hooks.feedback_loader(row, identity)
        _need(feedback.get("identity") == identity, "feedback_identity_mismatch")
        if not self.config["fake"]:
            source = feedback.get("source_hashes", {})
            _need(source.get("messages") == row["evidence_sha256"].get("native_replay/messages.json")
                  and source.get("calls") == row["evidence_sha256"].get("calls.jsonl"), "feedback_not_bound_to_audited_public_bytes")
        return feedback

    def skip_candidate(self, slot, reason):
        for index in range(7): self.logical(f"search/{slot['slot_id']}/candidate_{index}", reason=reason)

    def run_slot(self, slot, branch_blocked):
        task, method, sid = slot["task"], slot["method"], slot["slot_id"]
        incumbent = self.incumbents[task, method]
        p0 = digest(self.bundle["policies"][task])
        generation_parent = p0 if method == "B2" else incumbent
        terminal = {**slot, "manifest_sha256": self.mhash, "incumbent_before": incumbent,
                    "generation_parent_sha256": generation_parent, "incumbent_after": incumbent, "status": "planned"}
        folder = self.out / "slots" / sid
        if (task, method) in branch_blocked:
            for role in ("parent", "candidate"):
                for index in range(7): self.logical(f"search/{sid}/{role}_{index}", reason="branch_preflight_blocked")
            terminal["status"] = "branch_preflight_blocked"
            _freeze(folder / "terminal.json", terminal)
            return
        known = [r for r in self.cache.values() if r["cache_key"]["task"] == task
                 and r["cache_key"]["policy_sha256"] == incumbent and r["origin_slot_index"] < slot["index"]]
        known.sort(key=lambda r: self.cases[r["cache_key"]["case_id"]]["rank"])
        snapshot = [self.feedback(row) for row in known]
        _freeze(folder / "snapshot.json", {"policy_sha256": incumbent, "feedbacks": snapshot,
                                           "physical_refs": [r["physical_ref"] for r in known]})
        selection = self.hooks.select(task, method, slot["round_index"], self.identity["banks"][task],
                                     incumbent, snapshot, self.identity["permutations"])
        selected, regression = selection["selected_case_ids"], selection["regression_case_ids"]
        _need(len(selected) == len(set(selected)) == 7 and all(case in self.cases and self.cases[case]["task"] == task for case in selected),
              "invalid_selection_case_set")
        expected_R = {r["case_id"] for r in self.cases.values() if r["task"] == task and r["rank"] < 4}
        _need(set(regression) == expected_R and expected_R <= set(selected), "invalid_regression_set")
        _freeze(folder / "selection.json", selection)
        selected = sorted(selected, key=lambda case: self.cases[case]["rank"])
        parents = [self.rollout(f"search/{sid}/parent_{i}", self.cases[case], incumbent, slot["index"])
                   for i, case in enumerate(selected)]
        feedbacks = [self.feedback(self.cache[digest(cache_key(dict(self.cases[case], policy_sha256=incumbent)))]) for case in selected]
        package = self.hooks.feedback_builder(method, selection, feedbacks)
        _freeze(folder / "feedback.json", package)
        if generation_parent == p0:
            parent = {"kind": "p0", "policy_sha256": p0, "responses": self.bundle["policies"][task]["responses"]}
            ancestors = []
        else:
            previous = self.policies[generation_parent]
            parent = {"kind": "candidate", "policy_sha256": generation_parent, "candidate": previous["candidate"]}
            ancestors = [previous["candidate"]] + previous["ancestors"]
        context = {"task": task, "source_bundle_sha256": self.bundle["bundle_sha256"], "parent_policy_sha256": generation_parent}
        build_input = {"task": task, "method": method, "round_index": slot["round_index"], "generation_context": context,
            "generation_parent": parent, "feedback_package": None if method == "B2" else package,
            "selected_case_ids": selected, "case_ranks": {case: self.cases[case]["rank"] for case in selected},
            "task_context": self.identity["task_contexts"].get(task)}
        prompt = self.hooks.prompt_builder(build_input) if package.get("status") == "ready" else {"blocked": True, "metadata": package}
        _freeze(folder / "prompt_metadata.json", prompt.get("metadata", {}))
        if prompt.get("blocked"):
            self.skip_candidate(slot, "input_preflight_blocked")
            branch_blocked.add((task, method))
            terminal["status"] = "input_preflight_blocked"
            _freeze(folder / "terminal.json", terminal)
            return
        request = prompt["request_bytes"]
        try: validate_request(request)
        except (ValueError, TypeError):
            self.skip_candidate(slot, "input_preflight_blocked")
            branch_blocked.add((task, method))
            terminal["status"] = "input_preflight_blocked"
            _freeze(folder / "terminal.json", terminal)
            return
        if _body_has_secret(request, os.environ.get(self.config["credential_env"])):
            _freeze(folder / "request.redacted.json", {"request_sha256": _sha(request), "request_bytes": len(request),
                                                       "redacted": True, "reason": "credential_in_request"})
            self.skip_candidate(slot, "credential_in_request_not_dispatched")
            terminal.update(status="campaign_stop", generation_status="request_rejected")
            _freeze(folder / "terminal.json", terminal)
            raise CampaignStop("credential_in_frozen_request", sid)
        _freeze_bytes(folder / "request.body.json", request)
        _freeze(folder / "context.json", context)
        generation_folder = self.out / "operations" / "generation" / sid
        command = [self.config["python_executable"], "-m", "repro.repair.generation", "--request", str(folder / "request.body.json"),
            "--context", str(folder / "context.json"), "--out", str(generation_folder / "artifact"),
            "--base-url", self.config["base_url"], "--api-key-env", self.config["credential_env"], "--timeout-s", "900", "--run"]
        expected = {"context": context, "request_sha256": _sha(request), "request_bytes": request,
            "implementation": self.identity["implementation"], "implementation_sha256": digest(self.identity["implementation"]),
            "model": "gpt-6-astra", "max_tokens": 8192, "reasoning_effort": "high", "outer_timeout_s": 930,
            "prompt_metadata": prompt.get("metadata", {})}
        artifact, expected = self.operation("generation", sid, command, expected, self.hooks.generate)
        generation = self.hooks.audit_generation(str(artifact), expected)
        _freeze(folder / "generation_audit.json", generation)
        disposition = generation_disposition(generation)
        terminal["generation_status"] = generation["status"]
        if disposition == "campaign_stop":
            self.skip_candidate(slot, "campaign_stop_not_dispatched")
            terminal["status"] = "campaign_stop"
            _freeze(folder / "terminal.json", terminal)
            raise CampaignStop("generation_integrity_or_protocol_stop", sid)
        if disposition == "consume_slot":
            self.skip_candidate(slot, generation["status"] + "_not_dispatched")
            terminal["status"] = "generation_rejected"
        else:
            candidate = validate_candidate(generation["candidate"])
            _need(candidate["task"] == task and candidate["parent_policy_sha256"] == generation_parent,
                  "generated_candidate_context_mismatch")
            verify_source_parent(candidate, self.bundle, ancestors)
            chash = candidate["candidate_sha256"]
            _freeze(self.out / "policies" / f"{chash}.json", candidate)
            _freeze(self.out / "ancestors" / f"{chash}.json", ancestors)
            self.policies[chash] = {"candidate": candidate, "ancestors": ancestors}
            candidates = [self.rollout(f"search/{sid}/candidate_{i}", self.cases[case], chash, slot["index"])
                          for i, case in enumerate(selected)]
            decision = gate(parents, candidates, regression)
            _freeze(folder / "gate.json", decision)
            _need(decision["valid"], "gate_pair_or_access_integrity_failure")
            if decision["accepted"]:
                self.incumbents[task, method] = chash
                terminal["incumbent_after"] = chash
            terminal.update(status="accepted" if decision["accepted"] else "candidate_rejected", candidate_sha256=chash)
        _freeze(folder / "terminal.json", terminal)

    def run(self):
        # Any launch without a trusted execution record blocks all later work,
        # even if it belongs to a different method or final-audit case.
        for process in (self.out / "operations").glob("*/*/process.json"):
            _need((process.parent / "execution.json").exists(), "unknown_process")
        self.bootstrap()
        blocked = set()
        for slot in self.identity["slots"]:
            self.check()
            self.run_slot(slot, blocked)
            self.summary()
        finalists = {task: {"B0": digest(self.bundle["policies"][task]),
                           **{method: self.incumbents[task, method] for method in METHODS}} for task in TASKS}
        _freeze(self.out / "finalists.json", finalists)
        for task in TASKS:
            cases = sorted((r for r in self.cases.values() if r["task"] == task), key=lambda r: r["rank"])
            for method in ("B0",) + METHODS:
                for case in cases:
                    self.rollout(f"final/{task}/{method}/{case['case_id']}", case, finalists[task][method], 30)
                self.summary()

    def summary(self):
        logical = list(self.logical_records.values())
        terminals = [_read(p) for p in (self.out / "slots").glob("*/terminal.json")]
        generations = [_read(p) for p in (self.out / "slots").glob("*/generation_audit.json")]
        final = [r for r in logical if r["logical_id"].startswith("final/")]
        observed = [r for r in logical if r["state"] == "audited"]
        physical = list(self.physical_records.values())
        physical_processes = [path for path, row in self.process_records.items() if row["spec"]["kind"] == "evaluation"]
        physical_executions = [self.execution_records[path] for path in physical_processes if path in self.execution_records]
        generation_processes = [path for path, row in self.process_records.items() if row["spec"]["kind"] == "generation"]
        stopped = _read(self.out / "stop.json") if (self.out / "stop.json").exists() else None
        known_costs = [r["tokens"] for r in generations if type(r.get("tokens")) is dict
                       and type(r["tokens"].get("total_tokens")) is int]
        unknown_http = sum(type(r.get("http_attempts")) is not int for r in generations)
        known_wall = [r["wall_s"] for r in physical_executions if type(r.get("wall_s")) in (int, float)]
        summary = {"schema": SCHEMA, "manifest_sha256": self.mhash, "fake": self.config["fake"],
            "planned_generation_slots": 30, "terminal_generation_slots": len(terminals),
            "planned_rollout_slots": 1260, "recorded_logical_slots": len(logical),
            "audited_logical_slots": len(observed), "not_dispatched_slots": sum(r["state"] == "not_dispatched" for r in logical),
            "missing_logical_slots": 1260 - len(logical), "reused_logical_slots": sum(r["reused"] is True for r in observed),
            "unique_physical_artifacts": len(physical), "new_physical_executions": len(physical_processes),
            "new_audited_physical_executions": sum(r["origin_slot_index"] >= 0 for r in physical),
            "unknown_physical_processes": len(physical_processes) - len(physical_executions),
            "outer_timeout_physical_processes": sum(r.get("timed_out") is True for r in physical_executions),
            "known_physical_process_wall_s": sum(known_wall),
            "unknown_physical_process_wall_records": len(physical_processes) - len(known_wall),
            "physical_env_steps": sum(r["audit"]["env_steps"] for r in physical),
            "physical_env_steps_complete": sum(r["origin_slot_index"] >= 0 for r in physical) == len(physical_processes),
            "planned_final_slots": 720, "audited_final_slots": len(final),
            "observed_final_successes": sum(r["environment_success"] is True for r in final),
            "observed_final_success_fraction_planned": sum(r["environment_success"] is True for r in final) / 720,
            "http_attempts": sum(r["http_attempts"] for r in generations if type(r.get("http_attempts")) is int),
            "http_attempts_are_known_lower_bound": True, "unknown_http_attempt_records": unknown_http,
            "generation_audit_records": len(generations),
            "valid_generation_audit_records": sum(r.get("valid") is True for r in generations),
            "generation_launch_intents": len(generation_processes),
            "generation_attempt_accounting_complete": len(generation_processes) == len(generations) and unknown_http == 0,
            "known_generation_total_tokens": sum(r["total_tokens"] for r in known_costs),
            "unknown_generation_cost_records": len(generations) - len(known_costs),
            "costs_complete": len(generations) == 30 and len(known_costs) == 30,
            "source_development_cost": self.bundle.get("source_development_cost"),
            "confirmation_cost": self.identity.get("confirmation"), "stop": stopped,
            "complete": len(terminals) == 30 and len(logical) == 1260 and len(final) == 720 and stopped is None,
            "is_independent_final_report": False}
        path = self.out / "summary.json"
        temporary = self.out / "summary.tmp"
        temporary.write_text(json.dumps(summary, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(path)
        return summary


def run_campaign(out: Path, manifest: dict, bundle_bytes: bytes, protocol_bytes: bytes, hooks: Hooks, *, resume=False, repo=ROOT):
    """Kernel lock spans plan verification, every operation and summary update."""
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        campaign = _Campaign(out, manifest, bundle_bytes, protocol_bytes, hooks, repo)
        campaign.freeze(resume)
        if (out / "stop.json").exists():
            _need(_read(out / "stop.json")["manifest_sha256"] == manifest["identity_sha256"], "stop_identity_mismatch")
            return campaign.summary()
        try:
            campaign.run()
        except CampaignStop as exc:
            campaign.stop(exc.reason, exc.operation)
        except BaseException as exc:
            campaign.stop("unclassified_failure_" + type(exc).__name__)
        return campaign.summary()
