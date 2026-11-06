"""Independent read-only repair campaign accounting; never launches a worker.

The frozen manifest supplies the eligible cases and execution contract. Raw
generation/episode evidence is reaudited using repair.audit; serialized audits,
summary.json, finish self-assessments and logical success flags are not verdicts.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from repro.repair import audit as evidence

TASKS = ("BiPegTransfer", "NeedleRegrasp", "PegTransfer")
METHODS = ("B2", "B3", "B4", "C1", "A1")
KEYS = ("task", "seed", "case_id", "policy_sha256", "environment_identity", "observation_identity", "initial_identity")
digest = evidence.digest
need = evidence.need


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def read(path):
    return evidence.strict_json(Path(path).read_bytes().decode("utf-8"))


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def signed(value, field):
    need(value[field] == digest({k: v for k, v in value.items() if k != field}), "checksum differs: " + field)


def key(case, policy=None):
    result = {k: case[k] for k in KEYS}
    if policy is not None:
        result["policy_sha256"] = policy
    return result


def slots():
    rows = []
    for round_index in range(2):
        for task_index, task in enumerate(TASKS):
            shift = (task_index + round_index) % len(METHODS)
            for method in METHODS[shift:] + METHODS[:shift]:
                rows.append(dict(slot_id=f"{task}_{method}_r{round_index}", index=len(rows), task=task,
                                 method=method, round_index=round_index))
    return rows


def expected_episode(case, policy, source, implementation, candidate=None, ancestors=None):
    bootstrap = policy == digest(source)
    return {**key(case, policy), "kind": "bootstrap" if bootstrap else "candidate", "initial": case["initial"],
            "source_bundle_sha256": candidate["source_bundle_sha256"] if candidate else case["source_bundle_sha256"],
            "source_policy": source, "source_protocol_kind": "offline" if bootstrap else "repair",
            "implementation": implementation, "implementation_sha256": digest(implementation),
            "candidate": candidate, "ancestors": ancestors or [], "max_episode_steps": 50,
            "offline_budget_s": 120, "eligible_ref": case["eligible_case"] if bootstrap else None}


def gate(parent_rows, candidate_rows, regression):
    """Recompute the declared seven-case acceptance inequality, not scheduling."""
    result = dict(valid=False, accepted=False, reasons=[], parent_successes=None, candidate_successes=None,
                  repairs=[], regressions=[])
    if len(parent_rows) != 7 or len(candidate_rows) != 7:
        result["reasons"] = ["requires_seven_pairs"]
        return result
    parents = {r["case_id"]: r for r in parent_rows}
    candidates = {r["case_id"]: r for r in candidate_rows}
    if len(parents) != 7 or set(parents) != set(candidates) or len(set(regression)) != 4 or not set(regression) <= set(parents):
        result["reasons"] = ["case_set_mismatch"]
        return result
    for case, parent in parents.items():
        candidate = candidates[case]
        if any(r.get("valid") is not True or type(r.get("environment_success")) is not bool
               or r.get("policy_violation") or r.get("access_violation") or type(r.get("env_steps")) is not int
               or not 0 <= r["env_steps"] <= 50 for r in (parent, candidate)):
            result["reasons"] = ["invalid_evidence_or_access_violation"]
            return result
        if any(parent[k] != candidate[k] for k in KEYS if k != "policy_sha256"):
            result["reasons"] = ["pair_identity_mismatch"]
            return result
        if not parent["environment_success"] and candidate["environment_success"]:
            result["repairs"].append(case)
        if parent["environment_success"] and not candidate["environment_success"]:
            result["regressions"].append(case)
    before = sum(r["environment_success"] for r in parents.values())
    after = sum(r["environment_success"] for r in candidates.values())
    reasons = []
    if set(result["regressions"]) & set(regression): reasons.append("regression_in_R")
    if after <= before: reasons.append("no_strict_success_gain")
    if not result["repairs"]: reasons.append("no_failure_to_success")
    return dict(result, valid=True, accepted=not reasons, reasons=reasons, parent_successes=before, candidate_successes=after)


class Audit:
    def __init__(self, root, archive_root):
        self.root = Path(root).resolve()
        self.archive_root = Path(archive_root).resolve() if archive_root else ROOT
        self.hashes, self.errors = {}, []
        self.physical, self.logical, self.generations, self.terminals = {}, {}, [], []
        self.bootstrap_evidence = {}
        self.used_physical, self.expected_logical = set(), set()
        self.policies, self.ancestors, self.origins = {}, {}, {}

    def load(self, relative):
        path = self.root / relative
        self.hashes[str(relative).replace("\\", "/")] = file_hash(path)
        return read(path)

    def raw(self, relative):
        path = self.root / relative
        raw = path.read_bytes()
        self.hashes[str(relative).replace("\\", "/")] = hashlib.sha256(raw).hexdigest()
        return raw

    def external(self, ref):
        path = Path(ref)
        return path if path.is_absolute() else self.archive_root / path

    def error(self, location, exc):
        self.errors.append({"location": location, "error": str(exc)})

    def manifest(self):
        manifest = self.load("manifest.json")
        need(manifest["schema"] == "pyrua-surrol-repair-suite-v2", "unsupported repair manifest")
        need(digest(manifest["identity"]) == manifest["identity_sha256"], "manifest checksum differs")
        self.identity, self.mhash = manifest["identity"], manifest["identity_sha256"]
        self.config = self.identity["config"]
        config = self.config
        fixed = dict(model="gpt-6-astra", reasoning_effort="high", max_tokens=8192, automatic_retries=0,
            generation_attempts_per_branch=2, generation_timeout_s=900, generation_outer_timeout_s=930,
            offline_budget_s=120, episode_outer_timeout_s=150, max_episode_steps=50,
            max_request_bytes=128000, max_response_bytes=16777216, planned_bootstrap_slots=120,
            planned_search_slots=420, planned_final_slots=720, planned_generation_slots=30,
            planned_rollout_slots=1260, confirmation_repeat_slots=3)
        need(all(config.get(k) == v for k, v in fixed.items()), "manifest protocol/budget differs")
        need(type(config["fake"]) is bool, "manifest must declare synthetic/empirical")
        need(self.identity["slots"] == slots(), "generation slot order/identity differs")
        need(hashlib.sha256(self.raw("protocol.txt")).hexdigest() == self.identity["protocol_sha256"], "protocol document changed")
        raw_bundle = self.raw("source_bundle.json")
        need(hashlib.sha256(raw_bundle).hexdigest() == self.identity["bundle_file_sha256"], "bundle bytes changed")
        self.bundle = evidence.strict_json(raw_bundle.decode("utf-8"))
        signed(self.bundle, "bundle_sha256")
        need(self.bundle["bundle_sha256"] == self.identity["bundle_sha256"], "bundle identity differs")
        self.implementation = self.load("implementation.json")
        need(self.implementation == self.identity["implementation"], "implementation snapshot differs")
        need(self.implementation["repair_sources"]["files"]["repro/repair/audit.py"] == file_hash(Path(evidence.__file__)),
             "independent evidence auditor differs from frozen execution audit")
        self.cases = {}
        planned = self.identity["bootstrap"]
        need(len(planned) == 120 and {(r["task"], r["seed"]) for r in planned} == {
            (task, seed) for task in TASKS for seed in range(40)}, "bootstrap is not the fixed 120 cases")
        for raw_case in planned:
            case = dict(raw_case, source_bundle_sha256=self.bundle["bundle_sha256"], eligible_case=raw_case)
            need(case["case_id"] not in self.cases and case["rank"] == case["seed"], "duplicate/misranked case")
            source = self.bundle["policies"][case["task"]]
            need(case["policy_sha256"] == digest(source) and case["initial_identity"] == digest(case["initial"]), "case policy/initial identity differs")
            need(case["environment_identity"] == digest(self.implementation["frozen_dependencies"])
                 and case["observation_identity"] == digest({k: source["execution"][k]
                     for k in ("feedback", "images", "tool_choice", "nudges")}), "case environment/observation identity differs")
            self.cases[case["case_id"]] = case
        self.incumbents = {(task, method): digest(self.bundle["policies"][task]) for task in TASKS for method in METHODS}
        for cid in self.cases:
            self.expected_logical.add("bootstrap/" + cid)
        for slot in slots():
            self.expected_logical.update(f"search/{slot['slot_id']}/{role}_{i}" for role in ("parent", "candidate") for i in range(7))
        self.expected_logical.update(f"final/{task}/{method}/{cid}" for task in TASKS for method in ("B0",) + METHODS
                                     for cid, case in self.cases.items() if case["task"] == task)
        need(len(self.expected_logical) == 1260, "logical plan denominator differs")

    def operation(self, kind, operation_id, expected, policy=None):
        base = f"operations/{kind}/{operation_id}"
        process, execution = self.load(base + "/process.json"), self.load(base + "/execution.json")
        spec = process["spec"]
        need(process["manifest_sha256"] == execution["manifest_sha256"] == self.mhash
             and execution["operation_id"] == operation_id and spec["operation_id"] == operation_id and spec["kind"] == kind,
             "operation identity differs")
        need(process["spec_sha256"] == digest(spec), "operation spec checksum differs")
        suffix = f"/operations/{kind}/{operation_id}/artifact"
        artifact_ref = spec["artifact_dir"].replace("\\", "/")
        need(artifact_ref.endswith(suffix), "operation artifact path differs")
        original_root = artifact_ref[:-len(suffix)]
        need(original_root and spec["log_path"].replace("\\", "/") == original_root + f"/operations/{kind}/{operation_id}/process.log",
             "operation log path differs")
        python = self.config["python_executable"]
        if kind == "generation":
            command = [python, "-m", "repro.repair.generation", "--request", original_root + f"/slots/{operation_id}/request.body.json",
                "--context", original_root + f"/slots/{operation_id}/context.json", "--out", artifact_ref,
                "--base-url", self.config["base_url"], "--api-key-env", self.config["credential_env"], "--timeout-s", "900", "--run"]
        else:
            command = [python, "-m", "repro.repair.episode", "--candidate", original_root + f"/policies/{policy}.json",
                "--ancestors", original_root + f"/ancestors/{policy}.json", "--bundle", original_root + "/source_bundle.json",
                "--seed", str(expected["seed"]), "--out", artifact_ref,
                "--expected-implementation", original_root + "/implementation.json", "--run"]
        need(spec["command"] == command, "operation launch command differs from frozen contract")
        need(spec["expected_sha256"] == digest({k: v for k, v in expected.items() if k != "request_bytes"}),
             "operation expected identity differs")
        return self.root / base / "artifact", {**expected, "execution": execution, "process": process}, artifact_ref

    def physical_row(self, case, policy, origin, owner):
        cache_key = key(case, policy)
        cache_hash = digest(cache_key)
        self.used_physical.add(cache_hash)
        if cache_hash in self.physical:
            return self.physical[cache_hash]
        record = self.load(f"physical/{cache_hash}.json")
        need(record["cache_key_sha256"] == cache_hash and record["cache_key"] == cache_key, "physical cache identity differs")
        bootstrap = policy == digest(self.bundle["policies"][case["task"]])
        candidate = None if bootstrap else self.policies[policy]
        ancestors = [] if bootstrap else self.ancestors[policy]
        expected = expected_episode(case, policy, self.bundle["policies"][case["task"]], self.implementation, candidate, ancestors)
        if bootstrap:
            need(record["origin_slot_index"] == -1 and record["owner_logical_slot"] == "external_bootstrap"
                 and record["physical_ref"] == case["artifact_ref"], "bootstrap owner/reference differs")
            actual = self.external(case["artifact_ref"])
            original_ref = case["artifact_ref"]
        else:
            need(record["origin_slot_index"] == origin and record["owner_logical_slot"] == owner, "physical first owner/origin differs")
            actual, expected, original_ref = self.operation("evaluation", cache_hash, expected, policy)
            need(record["physical_ref"].replace("\\", "/") == original_ref, "physical reference substitutes an operation")
        need(record["expected"] == expected, "serialized physical expected differs from manifest-derived contract")
        checked = (dict(self.bootstrap_evidence[case["case_id"]]) if bootstrap else evidence.audit_episode(actual, expected))
        # Preserve archived provenance spelling when auditing a relocated copy.
        checked["artifact_ref"] = record["physical_ref"]
        need(checked["valid"] is True, "physical evidence invalid: " + str(checked["errors"]))
        need(checked == record["audit"] and checked["artifact_sha256"] == record["physical_sha256"], "physical audit snapshot/hash differs")
        if bootstrap:
            need(record["physical_sha256"] == case["artifact_sha256"], "eligible original artifact changed")
        self.physical[cache_hash] = {"record": record, "audit": checked}
        return self.physical[cache_hash]

    def logical_row(self, logical_id, case=None, policy=None, origin=-1, reason=None):
        row = self.load("logical/" + logical_id + ".json")
        need(logical_id in self.expected_logical and row["logical_id"] == logical_id and row["manifest_sha256"] == self.mhash,
             "logical slot identity differs")
        if reason is not None:
            need(row["state"] == "not_dispatched" and row["reason"] == reason
                 and all(row[k] is None for k in ("reused", "physical_ref", "physical_sha256", "cache_key_sha256", "environment_success")),
                 "not-dispatched slot contains a verdict/artifact or wrong reason")
            checked = None
        else:
            physical = self.physical_row(case, policy, origin, logical_id)
            record, checked = physical["record"], physical["audit"]
            need(row["state"] == "audited" and row["reason"] is None and type(row["reused"]) is bool
                 and row["reused"] == (record["owner_logical_slot"] != logical_id), "logical reuse/owner differs")
            need(all(row[k] == record[k] for k in ("physical_ref", "physical_sha256", "cache_key_sha256"))
                 and row["environment_success"] is checked["environment_success"], "logical mapping/verdict differs")
        self.logical[logical_id] = {"record": row, "audit": checked}
        return checked

    def snapshot(self, slot, incumbent):
        sid = slot["slot_id"]
        snapshot = self.load(f"slots/{sid}/snapshot.json")
        known = sorted((v for v in self.physical.values() if v["record"]["cache_key"]["task"] == slot["task"]
                       and v["record"]["cache_key"]["policy_sha256"] == incumbent
                       and v["record"]["origin_slot_index"] < slot["index"]),
                       key=lambda v: self.cases[v["audit"]["case_id"]]["rank"])
        need(snapshot["policy_sha256"] == incumbent and snapshot["physical_refs"] == [v["record"]["physical_ref"] for v in known]
             and len(snapshot["feedbacks"]) == len(known), "snapshot includes future/foreign/missing physical evidence")
        for feedback, physical in zip(snapshot["feedbacks"], known):
            signed(feedback, "feedback_sha256")
            row = physical["audit"]
            need(feedback["identity"] == {k: row[k] for k in ("task", "policy_sha256", "case_id", "environment_identity", "initial_identity")},
                 "snapshot feedback identity differs")
            need(feedback["outcome"]["audited"] is True and feedback["outcome"]["environment_success"] is row["environment_success"]
                 and feedback["outcome"]["env_steps"] == row["env_steps"], "snapshot feedback verdict differs")
            need(feedback["source_hashes"] == {"messages": row["evidence_sha256"]["native_replay/messages.json"],
                 "calls": row["evidence_sha256"]["calls.jsonl"]}, "snapshot feedback is not bound to public bytes")
        return snapshot

    def selection(self, slot, incumbent, snapshot):
        selected = self.load(f"slots/{slot['slot_id']}/selection.json")
        signed(selected, "selection_sha256")
        need(selected["stage"] == "pre_generation" and selected["task"] == slot["task"] and selected["method"] == slot["method"]
             and selected["round_index"] == slot["round_index"] and selected["current_policy_sha256"] == incumbent,
             "selection protocol/parent differs")
        feedback_hashes = [f["feedback_sha256"] for f in snapshot["feedbacks"]]
        need(selected["snapshot_feedback_sha256"] == feedback_hashes and selected["snapshot_sha256"] == digest(feedback_hashes), "selection snapshot hash differs")
        need(selected["bank_sha256"] == self.identity["banks"][slot["task"]]["bank_sha256"]
             and selected["permutations_sha256"] == self.identity["permutations"]["permutations_sha256"], "selection bank/permutation differs")
        ids = selected["selected_case_ids"]
        need(len(ids) == len(set(ids)) == 7 and all(cid in self.cases and self.cases[cid]["task"] == slot["task"] for cid in ids), "selection must contain seven task cases")
        ordered = sorted(ids, key=lambda cid: self.cases[cid]["rank"])
        need(ids == ordered, "model/rollout case order is not rank order")
        regression = sorted((cid for cid, c in self.cases.items() if c["task"] == slot["task"] and c["rank"] < 4), key=lambda cid: self.cases[cid]["rank"])
        need(selected["regression_case_ids"] == regression and set(regression) <= set(ids), "regression set differs from fixed first four cases")
        need(selected["selected_initial_identities"] == {cid: self.cases[cid]["initial_identity"] for cid in ids}
             and selected["selected_case_ranks"] == {cid: self.cases[cid]["rank"] for cid in ids}, "selection case identity differs")
        return selected

    def generation(self, slot, parent, package, selection, *, accounting_only=False):
        sid = slot["slot_id"]
        raw = self.raw(f"slots/{sid}/request.body.json")
        context = {"task": slot["task"], "source_bundle_sha256": self.bundle["bundle_sha256"], "parent_policy_sha256": parent}
        need(self.load(f"slots/{sid}/context.json") == context, "generation parent/context differs")
        metadata = self.load(f"slots/{sid}/prompt_metadata.json")
        request = evidence.strict_json(raw.decode("utf-8"))
        need(metadata["task"] == slot["task"] and metadata["method"] == slot["method"]
             and metadata["generation_parent_sha256"] == parent and metadata["generation_context_sha256"] == digest(context)
             and metadata["request_sha256"] == hashlib.sha256(raw).hexdigest() and metadata["request_bytes"] == len(raw),
             "prompt provenance differs")
        need(metadata["system_sha256"] == hashlib.sha256(request["messages"][0]["content"].encode()).hexdigest()
             and metadata["user_sha256"] == hashlib.sha256(request["messages"][1]["content"].encode()).hexdigest(), "prompt message checksum differs")
        if not accounting_only:
            payload = None if slot["method"] == "B2" else package["model_payload"]
            need(metadata["feedback_model_payload_sha256"] == digest(payload)
                 and metadata["task_context_sha256"] == self.identity["task_contexts"][slot["task"]]["context_sha256"], "prompt feedback/task context differs")
        expected = {"context": context, "request_sha256": hashlib.sha256(raw).hexdigest(), "request_bytes": raw,
            "implementation": self.implementation, "implementation_sha256": digest(self.implementation),
            "model": "gpt-6-astra", "max_tokens": 8192, "reasoning_effort": "high", "outer_timeout_s": 930, "prompt_metadata": metadata}
        folder, expected, original_ref = self.operation("generation", sid, expected)
        checked = evidence.audit_generation(folder, expected)
        checked["artifact_ref"] = original_ref
        self.generations.append(dict(slot_id=sid, accounting_only=accounting_only,
                                     parent_acceptance_verified=not accounting_only, **checked))
        need(checked["valid"] is True, "generation evidence invalid: " + str(checked["errors"]))
        if not accounting_only:
            need(self.load(f"slots/{sid}/generation_audit.json") == checked, "generation audit snapshot differs")
        return checked

    def run_slot(self, slot, blocked):
        sid, task, method = slot["slot_id"], slot["task"], slot["method"]
        folder = f"slots/{sid}"
        terminal = self.load(folder + "/terminal.json")
        before = self.incumbents[task, method]
        p0 = digest(self.bundle["policies"][task])
        parent = p0 if method == "B2" else before
        need(all(terminal.get(k) == v for k, v in slot.items()) and terminal["manifest_sha256"] == self.mhash,
             "terminal slot/manifest differs")
        need(terminal["incumbent_before"] == before and terminal["generation_parent_sha256"] == parent,
             "terminal incumbent or B2 generation parent differs")
        if (task, method) in blocked:
            need(terminal["status"] == "branch_preflight_blocked" and terminal["incumbent_after"] == before, "blocked branch resumed")
            for role in ("parent", "candidate"):
                for i in range(7): self.logical_row(f"search/{sid}/{role}_{i}", reason="branch_preflight_blocked")
            need(not (self.root / f"operations/generation/{sid}").exists(), "blocked branch made a generation attempt")
            self.terminals.append(terminal)
            return
        snapshot = self.snapshot(slot, before)
        selection = self.selection(slot, before, snapshot)
        selected = selection["selected_case_ids"]
        parents = [self.logical_row(f"search/{sid}/parent_{i}", self.cases[cid], before, slot["index"])
                   for i, cid in enumerate(selected)]
        package = self.load(folder + "/feedback.json")
        signed(package, "package_sha256")
        host = package["host_metadata"]
        need(host["method"] == method and host["selection_sha256"] == selection["selection_sha256"]
             and host["current_policy_sha256"] == before and host["model_case_order"] == selected,
             "feedback package identity/order differs")
        need(len(host["cases"]) == 7 and [r["case_id"] for r in host["cases"]] == selected, "feedback host case order differs")
        payload = package["model_payload"]
        need(package["model_payload_sha256"] == (digest(payload) if payload is not None else None), "feedback model payload checksum differs")
        if method == "B2":
            need(payload is None, "independent B2 retry received development feedback")
        elif package["status"] == "ready":
            fields = {"summary"} if method == "B3" else {"summary", "trace"}
            need(type(payload) is dict and set(payload) == {"cases"} and len(payload["cases"]) == 7
                 and all(set(case) == fields for case in payload["cases"]), "feedback richness differs")
        if terminal["status"] == "input_preflight_blocked":
            metadata = self.load(folder + "/prompt_metadata.json")
            need(package.get("blocked") is True or metadata.get("request_bytes", 0) > 128000,
                 "preflight block lacks a recorded capacity failure")
            need(terminal["incumbent_after"] == before and not (self.root / f"operations/generation/{sid}").exists(),
                 "preflight block changed incumbent or called model")
            for i in range(7): self.logical_row(f"search/{sid}/candidate_{i}", reason="input_preflight_blocked")
            blocked.add((task, method))
            self.terminals.append(terminal)
            return
        need(package["status"] == "ready" and package["blocked"] is False, "generation used blocked feedback")
        generated = self.generation(slot, parent, package, selection)
        need(terminal.get("generation_status") == generated["status"], "terminal generation status differs")
        if generated["status"] != "valid_candidate":
            consumable = generated["status"] in ("invalid_candidate", "transport_error") or generated["status"] == "http_error" and (
                generated["http_status"] == 429 or 500 <= generated["http_status"] <= 599)
            need(consumable and terminal["status"] == "generation_rejected" and terminal["incumbent_after"] == before,
                 "generation rejection/stop disposition differs")
            for i in range(7): self.logical_row(f"search/{sid}/candidate_{i}", reason=generated["status"] + "_not_dispatched")
            need(not (self.root / (folder + "/gate.json")).exists(), "rejected generation has a candidate gate")
        else:
            candidate = generated["candidate"]
            chash = candidate["candidate_sha256"]
            ancestry = [] if parent == p0 else [self.policies[parent]] + self.ancestors[parent]
            need(self.load(f"policies/{chash}.json") == candidate and self.load(f"ancestors/{chash}.json") == ancestry,
                 "stored policy/ancestor chain differs from original generation")
            if chash in self.policies:
                need(self.policies[chash] == candidate and self.ancestors[chash] == ancestry, "same policy hash has conflicting lineage")
            self.policies[chash], self.ancestors[chash] = candidate, ancestry
            self.origins.setdefault(chash, sid)
            candidates = [self.logical_row(f"search/{sid}/candidate_{i}", self.cases[cid], chash, slot["index"])
                          for i, cid in enumerate(selected)]
            decision = gate(parents, candidates, selection["regression_case_ids"])
            need(self.load(folder + "/gate.json") == decision and decision["valid"], "gate differs from independently audited seven pairs")
            need(terminal["candidate_sha256"] == chash and terminal["status"] == ("accepted" if decision["accepted"] else "candidate_rejected")
                 and terminal["incumbent_after"] == (chash if decision["accepted"] else before), "terminal acceptance/incumbent differs")
            if decision["accepted"]:
                self.incumbents[task, method] = chash
        self.terminals.append(terminal)

    def confirmations(self):
        frozen = self.identity["confirmation"]
        need(frozen["complete_valid"] is True and frozen["verified_cases"] == 3
             and frozen["not_in_original_bank_denominator"] is True, "confirmation cohort is not the three extra attempts")
        plan_path = self.external(frozen["plan_ref"])
        need(file_hash(plan_path) == frozen["plan_sha256"], "confirmation plan bytes changed")
        plan = read(plan_path)
        need(plan["source_bundle_sha256"] == self.bundle["bundle_sha256"], "confirmation plan source differs")
        need(len(self.bootstrap_evidence) == 120, "confirmation requires all original bootstrap verdicts")
        failed = sorted((c for c in self.cases.values() if not self.bootstrap_evidence[c["case_id"]]["environment_success"]),
                        key=lambda c: (TASKS.index(c["task"]), c["rank"]))
        need(frozen["case_ids"] == [c["case_id"] for c in failed[:3]], "confirmation did not select the first three original failures")
        steps = 0
        need(len(frozen["cases"]) == len(plan["cells"]) == 3, "confirmation count differs")
        for item, planned, case in zip(frozen["cases"], plan["cells"], failed):
            need(item["case_id"] == case["case_id"] and (item["task"], item["seed"]) == (case["task"], case["seed"]), "confirmation case differs")
            need((planned["task"], planned["seed"]) == (case["task"], case["seed"]), "confirmation planned case differs")
            checked = item["independent_audit"]
            need(checked["complete_valid"] is True and checked["valid_episodes"] == 1
                 and checked["manifest_sha256"] == planned["manifest_sha256"]
                 and checked["bundle_sha256"] == self.bundle["bundle_sha256"], "confirmation independent evidence differs")
            row = checked["episodes"][0]
            need(row["valid"] is True and row["success"] is False and row["initial_evidence"] == case["initial"], "confirmed failure/initial evidence differs")
            folder = self.external(item["artifact_ref"])
            need(folder.resolve() != self.external(case["artifact_ref"]).resolve()
                 and planned["original_episode"] == case["artifact_ref"]
                 and file_hash(self.external(case["artifact_ref"]) / "result.json") == planned["original_result_sha256"],
                 "confirmation reused or replaced the original attempt")
            for name, expected_hash in row["evidence_sha256"].items():
                need(not Path(name).is_absolute() and ".." not in Path(name).parts, "unsafe confirmation evidence path")
                need(file_hash(folder / name) == expected_hash, "confirmation artifact changed: " + name)
            execution, result = read(folder / "execution.json"), read(folder / "result.json")
            need(execution["timed_out"] is False and execution["exit_code"] == 0 and result["environment_success"] is False
                 and result["env_steps"] == row["env_steps"] == item["env_steps"], "confirmation outcome/outer terminal differs")
            need(all(result[k] == 0 for k in ("evaluation_model_calls", "evaluation_tokens", "network_requests")), "confirmation API accounting differs")
            steps += evidence.integer(row["env_steps"], "confirmation steps")
        need(steps == frozen["additional_environment_steps"] and frozen["additional_model_calls"] == frozen["additional_tokens"] == 0,
             "confirmation additional costs differ")
        return {"valid": True, "extra_episodes": 3, "environment_steps": steps, "model_calls": 0, "tokens": 0,
                "case_ids": frozen["case_ids"], "plan_sha256": frozen["plan_sha256"],
                "verification": "Rehashed the frozen independent audit's raw evidence; repeats remain outside the original bank and final scores."}

    def run(self):
        self.manifest()
        # Original B0 evidence exists before scheduling starts. Audit it even in
        # a plan-only snapshot; this does not invent any missing logical record.
        for cid, case in self.cases.items():
            try:
                expected = expected_episode(case, case["policy_sha256"], self.bundle["policies"][case["task"]], self.implementation)
                checked = evidence.audit_episode(self.external(case["artifact_ref"]), expected)
                checked["artifact_ref"] = case["artifact_ref"]
                need(checked["valid"] is True and checked["artifact_sha256"] == case["artifact_sha256"],
                     "original bootstrap evidence invalid: " + str(checked["errors"]))
                self.bootstrap_evidence[cid] = checked
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                self.error("original_bootstrap/" + cid, exc)
        for cid, case in self.cases.items():
            try:
                self.logical_row("bootstrap/" + cid, case, case["policy_sha256"])
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                self.error("bootstrap/" + cid, exc)
        blocked, uncertain = set(), set()
        for slot in slots():
            try:
                self.run_slot(slot, blocked)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                self.error("slots/" + slot["slot_id"], exc)
                uncertain.add((slot["task"], slot["method"]))
        finalists = {task: {"B0": digest(self.bundle["policies"][task]),
                     **{method: self.incumbents[task, method] for method in METHODS}} for task in TASKS}
        try:
            need(self.load("finalists.json") == finalists, "final policies differ from reconstructed accepted incumbents")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.error("finalists.json", exc)
            uncertain.update((task, method) for task in TASKS for method in METHODS)
        for task in TASKS:
            for method in ("B0",) + METHODS:
                for cid, case in self.cases.items():
                    if case["task"] != task: continue
                    logical_id = f"final/{task}/{method}/{cid}"
                    try:
                        need((task, method) not in uncertain, "final policy acceptance lineage is not verified")
                        self.logical_row(logical_id, case, finalists[task][method], 30)
                    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                        self.error(logical_id, exc)
        actual_logical = {p.relative_to(self.root / "logical").as_posix()[:-5] for p in (self.root / "logical").rglob("*.json")}
        if actual_logical != self.expected_logical:
            self.error("logical", f"missing={len(self.expected_logical - actual_logical)}, unexpected={sorted(actual_logical - self.expected_logical)}")
        actual_physical = {p.stem for p in (self.root / "physical").glob("*.json")}
        if actual_physical != set(self.physical):
            self.error("physical", "unverified/orphan physical records: " + str(sorted(actual_physical - set(self.physical))))
        actual_policies = {p.stem for p in (self.root / "policies").glob("*.json")}
        actual_ancestors = {p.stem for p in (self.root / "ancestors").glob("*.json")}
        if actual_policies != set(self.policies) or actual_ancestors != set(self.policies):
            self.error("policies", "orphan or unaudited generated policies")
        actual_terminals = {p.parent.name for p in (self.root / "slots").glob("*/terminal.json")}
        planned_terminals = {s["slot_id"] for s in slots()}
        if actual_terminals != planned_terminals:
            self.error("terminals", f"missing={len(planned_terminals - actual_terminals)}, unexpected={sorted(actual_terminals - planned_terminals)}")
        actual_generations = {p.name for p in (self.root / "operations/generation").glob("*") if p.is_dir()}
        known_generations = {g["slot_id"] for g in self.generations}
        # A crash after a paid response but before terminal.json must not hide
        # observed cost. Reaudit the raw request/receipt without claiming that
        # the parent was an accepted incumbent or admitting its candidate.
        by_slot = {s["slot_id"]: s for s in slots()}
        for sid in sorted(actual_generations - known_generations):
            try:
                need(sid in by_slot, "unplanned generation operation")
                context = self.load(f"slots/{sid}/context.json")
                self.generation(by_slot[sid], context["parent_policy_sha256"], None, None, accounting_only=True)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                self.error("generation_accounting/" + sid, exc)
        known_generations = {g["slot_id"] for g in self.generations}
        if actual_generations != known_generations:
            self.error("generation", "unverified/orphan generation operations: " + str(sorted(actual_generations - known_generations)))
        actual_evaluations = {p.name for p in (self.root / "operations/evaluation").glob("*") if p.is_dir()}
        checked_evaluations = {h for h, p in self.physical.items() if p["record"]["origin_slot_index"] >= 0}
        if actual_evaluations != checked_evaluations:
            self.error("evaluation", "unverified/orphan physical operations: " + str(sorted(actual_evaluations - checked_evaluations)))
        confirmation = None
        try:
            confirmation = self.confirmations()
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            self.error("confirmation", exc)
        stop = None
        if (self.root / "stop.json").exists():
            stop = self.load("stop.json")
            self.error("stop.json", "campaign stopped; no complete final claim")
        return self.report(actual_logical, actual_generations, actual_evaluations, confirmation, stop)

    def report(self, actual_logical, actual_generations, actual_evaluations, confirmation, stop):
        method_reports = {}
        for method in ("B0",) + METHODS:
            tasks = {}
            for task in TASKS:
                rows = [item["audit"] for name, item in self.logical.items() if name.startswith(f"final/{task}/{method}/") and item["audit"]]
                success = sum(r["environment_success"] is True for r in rows)
                tasks[task] = {"planned": 40, "verified": len(rows), "successes": success,
                               "success_fraction_planned": success / 40 if len(rows) == 40 else None,
                               "complete": len(rows) == 40, "environment_steps_logical": sum(r["env_steps"] for r in rows)}
            method_reports[method] = {"planned": 120, "verified": sum(r["verified"] for r in tasks.values()),
                "successes": sum(r["successes"] for r in tasks.values()),
                "success_fraction_planned": sum(r["successes"] for r in tasks.values()) / 120
                    if all(r["complete"] for r in tasks.values()) else None, "tasks": tasks}
        known_cost = [g for g in self.generations if g["tokens"] is not None]
        unknown_cost = len(actual_generations) - len(known_cost)
        token_totals = {k: sum(g["tokens"][k] for g in known_cost if g["tokens"].get(k) is not None) for k in evidence.TOKENS}
        token_coverage = {k: sum(g["tokens"].get(k) is not None for g in known_cost) for k in evidence.TOKENS}
        not_dispatched = sum(t["status"] in ("input_preflight_blocked", "branch_preflight_blocked") for t in self.terminals)
        generation_slots_accounted = len(actual_generations) + not_dispatched == 30
        token_complete = {k: generation_slots_accounted and token_coverage[k] == len(actual_generations) for k in evidence.TOKENS}
        physical_rows = list(self.bootstrap_evidence.values()) + [v["audit"] for v in self.physical.values()
                                                                  if v["record"]["origin_slot_index"] >= 0]
        complete = not self.errors and len(self.terminals) == 30 and len(self.logical) == 1260
        all_audited = [v for v in self.logical.values() if v["audit"] is not None]
        by_phase = {}
        for phase, denominator in (("bootstrap", 120), ("search", 420), ("final", 720)):
            rows = [v for name, v in self.logical.items() if name.startswith(phase + "/")]
            by_phase[phase] = {"planned": denominator, "verified_logical": len(rows),
                "audited": sum(v["audit"] is not None for v in rows), "not_dispatched": sum(v["audit"] is None for v in rows),
                "missing_or_invalid": denominator - len(rows), "successes": sum(v["audit"] is not None and v["audit"]["environment_success"] for v in rows)}
        return {"schema": "pyrua-surrol-repair-independent-report-v2", "complete_valid": complete,
            "result_status": "complete_valid" if complete else "partial_or_invalid", "fake": self.config["fake"],
            "evaluation_split": "development; no held-out claim", "manifest_sha256": self.mhash,
            "bundle_sha256": self.bundle["bundle_sha256"], "protocol_sha256": self.identity["protocol_sha256"],
            "reporter_source_sha256": file_hash(Path(__file__)), "evidence_auditor_source_sha256": file_hash(Path(evidence.__file__)),
            "planned_generation_slots": 30, "verified_terminal_slots": len(self.terminals),
            "terminal_statuses": dict(Counter(t["status"] for t in self.terminals)), "logical": by_phase,
            "recorded_logical_files": len(actual_logical), "verified_reused_logical_slots": sum(v["record"]["reused"] is True for v in all_audited),
            "methods": method_reports, "generation_cost": {
                "physical_attempt_records": len(actual_generations), "audited_records": len(self.generations),
                "verified_records": sum(g["valid"] for g in self.generations),
                "accounting_only_records": sum(g["accounting_only"] for g in self.generations),
                "not_dispatched_terminal_slots": not_dispatched,
                "http_attempts_known_lower_bound": sum(g["http_attempts"] for g in self.generations if type(g.get("http_attempts")) is int),
                "unknown_cost_records": unknown_cost, "known_token_totals": token_totals, "token_coverage_records": token_coverage,
                "generation_wall_s_known_lower_bound": sum(g.get("wall_s", 0) for g in self.generations),
                "tokens": {k: token_totals[k] if token_complete[k] else None for k in evidence.TOKENS},
                "complete_required_usage": all(token_complete[k] for k in ("input_tokens", "output_tokens", "total_tokens")),
                "records": self.generations},
            "evaluation_cost": {"unique_verified_physical_episodes": len(physical_rows),
                "new_physical_processes": len(actual_evaluations), "new_verified_physical_episodes": sum(v["record"]["origin_slot_index"] >= 0 for v in self.physical.values()),
                "environment_steps_unique_verified": sum(r["env_steps"] for r in physical_rows),
                "episode_wall_s_unique_verified": sum(r["wall_s"] for r in physical_rows),
                "process_wall_s_unique_verified": sum(c["execution"]["wall_s"] for cid, c in self.cases.items() if cid in self.bootstrap_evidence)
                    + sum(v["record"]["expected"]["execution"]["wall_s"] for v in self.physical.values() if v["record"]["origin_slot_index"] >= 0),
                "model_calls": 0 if complete else None, "tokens": 0 if complete else None, "network_requests": 0 if complete else None,
                "verified_model_calls": 0, "verified_tokens": 0, "verified_network_requests": 0,
                "recorded_dispatches_unique_verified": sum(r["recorded_dispatches"] for r in physical_rows)},
            "original_bootstrap_evidence": {"planned": 120, "verified": len(self.bootstrap_evidence),
                "successes": sum(r["environment_success"] for r in self.bootstrap_evidence.values()),
                "reported_separately_from_missing_logical_slots": True},
            "source_development_cost_once": self.bundle["source_development_cost"], "confirmation_extra_cost": confirmation,
            "stop": stop, "errors": self.errors, "artifact_hashes": dict(sorted(self.hashes.items())),
            "notes": ["Fixed denominators: 120 bootstrap, 420 search and 720 final logical slots; 30 generation slots may include declared preflight blocks.",
                "Each task/method has 40 development cases; each method totals 120. These are reused development scenes, not held-out generalization.",
                "Logical reuse never multiplies source generation cost or unique physical execution cost. Full and selected-source subtotals are not additive.",
                "Unknown/missing/outer-timeout evidence supplies no verified environment verdict; token sums are known lower bounds when coverage is incomplete.",
                "Final success fractions are null until the full task/method denominator is verified; partial successes are observed counts only.",
                "Backend success is independent of finish claims and ordinary Python exceptions. Gate acceptance also requires the declared access/evidence checks.",
                "Provider model strings are self-reported; zero evaluation network use follows bound implementation and logs, not independent packet capture.",
                "Selection snapshots are checked for prior same-policy evidence and frozen case/provenance bindings; this report does not rerun the sampler or prompt builder.",
                "Accounting-only generation records can verify spent provider tokens after a missing terminal; they never certify parent acceptance or admit a candidate to final scores.",
                "Confirmation repeats are checked against their frozen independent evidence and kept outside all 1260 logical slots."]}


def audit(root, archive_root=None):
    """Return a strict report; invalid manifests raise, missing episodes do not."""
    return Audit(root, archive_root).run()


def markdown(report):
    def observed(value):
        if value["verified"] == value["planned"]:
            return f"{value['successes']}/{value['planned']}"
        return f"{value['successes']} observed; {value['verified']}/{value['planned']} verified"

    lines = [f"Repair development report: {report['result_status']}", "",
             f"Synthetic artifacts: {report['fake']}. Generation terminals: {report['verified_terminal_slots']}/30.", "",
             "| Method | BiPegTransfer | NeedleRegrasp | PegTransfer | Total |", "|---|---:|---:|---:|---:|"]
    for method, value in report["methods"].items():
        cells = [observed(value['tasks'][task]) for task in TASKS]
        lines.append("| " + " | ".join([method] + cells + [observed(value)]) + " |")
    cost = report["generation_cost"]
    lines += ["", "All cases are development scenes; no held-out claim.", "",
              f"Verified final slots: {report['logical']['final']['audited']}/720. Unique verified physical episodes: {report['evaluation_cost']['unique_verified_physical_episodes']}.",
              f"Generation tokens: {cost['tokens']['total_tokens'] if cost['tokens']['total_tokens'] is not None else 'unknown'}; known lower bound {cost['known_token_totals']['total_tokens']}; unknown-cost records {cost['unknown_cost_records']}.",
              f"Integrity errors: {len(report['errors'])}.", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--archive-root", type=Path)
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args(argv)
    root, out = args.suite.resolve(), args.out.resolve()
    for destination in (out, args.markdown.resolve() if args.markdown else None):
        if destination is not None and (destination == root or root in destination.parents):
            parser.error("reports must be outside the read-only source suite")
    try:
        report = audit(root, args.archive_root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    if not report["complete_valid"] and not args.allow_partial:
        parser.error("refusing final report: evidence is incomplete or inconsistent")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(markdown(report), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("result_status", "fake", "verified_terminal_slots")}))


if __name__ == "__main__":
    main()
