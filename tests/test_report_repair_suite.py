"""Synthetic complete archives; no scheduler, provider or simulator is run."""
import copy
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr

from repro.repair import audit as evidence
from scripts import report_repair_suite as report
from tests.test_repair_audit import Episode, Generation, checksum, read, write, mutate, policy, responses


class Archive:
    def __init__(self, base):
        self.base = Path(base)
        self.root = self.base / "suite"
        self.root.mkdir(parents=True)
        episodes = []
        for task in report.TASKS:
            for seed in range(40):
                fixture = Episode(self.base / "source" / f"{task}_{seed}", task=task, seed=seed,
                                  bootstrap=True, success=seed != 4)
                episodes.append(fixture)
        self.implementation = copy.deepcopy(episodes[0].expected["implementation"])
        self.implementation["repair_sources"] = {"files": {"repro/repair/generation.py": "e" * 64,
            "repro/repair/audit.py": report.file_hash(Path(evidence.__file__))}}
        self.bundle = {"policies": {t: next(e.expected["source_policy"] for e in episodes if e.expected["task"] == t)
                                    for t in report.TASKS},
                       "source_development_cost": {"full_selected_pilot": {"total_tokens": 100},
                                                   "selected_cells_subset": {"total_tokens": 60}}}
        self.bundle["bundle_sha256"] = checksum(self.bundle)
        self.cases, self.rows = [], {}
        for fixture in episodes:
            task, seed = fixture.expected["task"], fixture.expected["seed"]
            for name in ("protocol.json", "result.json", "initial.json"):
                value = read(fixture.folder / name)
                if name == "protocol.json":
                    value["bundle_sha256"] = self.bundle["bundle_sha256"]
                else:
                    value["bundle_sha256"] = self.bundle["bundle_sha256"]
                    value["protocol"]["bundle_sha256"] = self.bundle["bundle_sha256"]
                write(fixture.folder / name, value)
            old = fixture.expected["eligible_row"]
            old["evidence_sha256"] = {name: report.file_hash(fixture.folder / name) for name in old["evidence_sha256"]}
            cid = f"case_{task}_{seed}"
            case = {k: fixture.expected[k] for k in ("task", "seed", "policy_sha256", "environment_identity",
                      "observation_identity", "initial_identity", "initial", "cohort", "execution", "process")}
            case.update(case_id=cid, rank=seed, artifact_ref=fixture.folder.relative_to(self.base).as_posix(),
                        eligible_row=old, eligible_row_sha256=checksum(old))
            expected = self.episode_expected(case)
            row = evidence.audit_episode(fixture.folder, expected)
            assert row["valid"], row
            row["artifact_ref"] = case["artifact_ref"]
            case["artifact_sha256"] = row["artifact_sha256"]
            self.cases.append(case)
            self.rows[cid] = row
        self.confirmation = self.make_confirmation()
        self.protocol = b"Synthetic development protocol, never a model experiment."
        bundle_raw = json.dumps(self.bundle).encode()
        config = dict(fake=True, model="gpt-6-astra", reasoning_effort="high", max_tokens=8192, automatic_retries=0,
            generation_attempts_per_branch=2, generation_timeout_s=900, generation_outer_timeout_s=930,
            offline_budget_s=120, episode_outer_timeout_s=150, max_episode_steps=50,
            max_request_bytes=128000, max_response_bytes=16777216, planned_bootstrap_slots=120,
            planned_search_slots=420, planned_final_slots=720, planned_generation_slots=30,
            planned_rollout_slots=1260, confirmation_repeat_slots=3, python_executable="/synthetic/python",
            base_url="http://127.0.0.1:18317/v1", credential_env="OPENAI_API_KEY")
        self.identity = {"config": config, "slots": report.slots(), "bootstrap": self.cases,
            "implementation": self.implementation, "bundle_sha256": self.bundle["bundle_sha256"],
            "bundle_file_sha256": evidence.sha(bundle_raw), "protocol_sha256": evidence.sha(self.protocol),
            "banks": {t: {"bank_sha256": checksum([t, "synthetic-bank"])} for t in report.TASKS},
            "permutations": {"permutations_sha256": "f" * 64},
            "task_contexts": {t: {"context_sha256": checksum([t, "public context"])} for t in report.TASKS},
            "confirmation": self.confirmation}
        self.manifest = {"schema": "pyrua-surrol-repair-suite-v2", "identity": self.identity,
                         "identity_sha256": checksum(self.identity)}
        self.mhash = self.manifest["identity_sha256"]
        write(self.root / "manifest.json", self.manifest)
        (self.root / "source_bundle.json").write_bytes(bundle_raw)
        (self.root / "protocol.txt").write_bytes(self.protocol)
        write(self.root / "implementation.json", self.implementation)
        for case in self.cases:
            expected = self.episode_expected(case)
            row = self.rows[case["case_id"]]
            cache_key = report.key(case)
            cache_hash = checksum(cache_key)
            record = {"cache_key": cache_key, "cache_key_sha256": cache_hash, "expected": expected,
                "audit": row, "origin_slot_index": -1, "owner_logical_slot": "external_bootstrap",
                "physical_ref": case["artifact_ref"], "physical_sha256": row["artifact_sha256"]}
            write(self.root / f"physical/{cache_hash}.json", record)
            self.logical("bootstrap/" + case["case_id"], case)
        for slot in report.slots():
            self.slot(slot)
        finalists = {t: {m: checksum(self.bundle["policies"][t]) for m in ("B0",) + report.METHODS} for t in report.TASKS}
        write(self.root / "finalists.json", finalists)
        for case in self.cases:
            for method in ("B0",) + report.METHODS:
                self.logical(f"final/{case['task']}/{method}/{case['case_id']}", case)

    def episode_expected(self, case):
        return {**report.key(case), "kind": "bootstrap", "initial": case["initial"],
            "source_bundle_sha256": self.bundle["bundle_sha256"], "source_policy": self.bundle["policies"][case["task"]],
            "source_protocol_kind": "offline", "implementation": self.implementation,
            "implementation_sha256": checksum(self.implementation), "candidate": None, "ancestors": [],
            "max_episode_steps": 50, "offline_budget_s": 120, "eligible_ref": case}

    def make_confirmation(self):
        failed = [c for c in self.cases if c["seed"] == 4]
        planned, verified = [], []
        for case in failed:
            source = self.base / case["artifact_ref"]
            target = self.base / "confirmation" / case["case_id"]
            shutil.copytree(source, target)
            old = copy.deepcopy(case["eligible_row"])
            entry = {"task": case["task"], "seed": case["seed"], "original_episode": case["artifact_ref"],
                "out": target.parent.relative_to(self.base).as_posix(), "manifest_sha256": "a" * 64,
                "original_result_sha256": report.file_hash(source / "result.json")}
            planned.append(entry)
            checked = {"complete_valid": True, "valid_episodes": 1, "manifest_sha256": "a" * 64,
                       "bundle_sha256": self.bundle["bundle_sha256"], "episodes": [old]}
            verified.append({"case_id": case["case_id"], "task": case["task"], "seed": case["seed"],
                "artifact_ref": target.relative_to(self.base).as_posix(), "independent_audit": checked, "env_steps": 3})
        plan = {"cells": planned, "source_bundle_sha256": self.bundle["bundle_sha256"]}
        path = self.base / "confirmation/plan.json"
        write(path, plan)
        return {"complete_valid": True, "verified_cases": 3, "not_in_original_bank_denominator": True,
            "case_ids": [c["case_id"] for c in failed], "plan_ref": path.relative_to(self.base).as_posix(),
            "plan_sha256": report.file_hash(path), "cases": verified, "additional_environment_steps": 9,
            "additional_model_calls": 0, "additional_tokens": 0}

    def logical(self, lid, case=None, reason=None):
        row = {"logical_id": lid, "manifest_sha256": self.mhash, "state": "audited" if case else "not_dispatched",
               "reused": True if case else None, "physical_ref": case["artifact_ref"] if case else None,
               "physical_sha256": case["artifact_sha256"] if case else None,
               "cache_key_sha256": checksum(report.key(case)) if case else None,
               "environment_success": self.rows[case["case_id"]]["environment_success"] if case else None, "reason": reason}
        write(self.root / f"logical/{lid}.json", row)

    def slot(self, slot):
        sid, task, method = slot["slot_id"], slot["task"], slot["method"]
        folder = self.root / "slots" / sid
        cases = [c for c in self.cases if c["task"] == task]
        p0 = checksum(self.bundle["policies"][task])
        feedbacks = []
        for case in cases:
            row = self.rows[case["case_id"]]
            feedback = {"identity": {k: row[k] for k in ("task", "policy_sha256", "case_id", "environment_identity", "initial_identity")},
                "outcome": {"audited": True, "environment_success": row["environment_success"], "env_steps": row["env_steps"]},
                "source_hashes": {"messages": row["evidence_sha256"]["native_replay/messages.json"], "calls": row["evidence_sha256"]["calls.jsonl"]}}
            feedback["feedback_sha256"] = checksum(feedback)
            feedbacks.append(feedback)
        write(folder / "snapshot.json", {"policy_sha256": p0, "physical_refs": [c["artifact_ref"] for c in cases], "feedbacks": feedbacks})
        selected = cases[:7]
        ids = [c["case_id"] for c in selected]
        selection = {"stage": "pre_generation", "task": task, "method": method, "round_index": slot["round_index"],
            "current_policy_sha256": p0, "snapshot_feedback_sha256": [f["feedback_sha256"] for f in feedbacks],
            "snapshot_sha256": checksum([f["feedback_sha256"] for f in feedbacks]),
            "bank_sha256": self.identity["banks"][task]["bank_sha256"], "permutations_sha256": "f" * 64,
            "selected_case_ids": ids, "regression_case_ids": ids[:4],
            "selected_initial_identities": {c["case_id"]: c["initial_identity"] for c in selected},
            "selected_case_ranks": {c["case_id"]: c["rank"] for c in selected}}
        selection["selection_sha256"] = checksum(selection)
        write(folder / "selection.json", selection)
        payload = None if method == "B2" else {"cases": [{"summary": "synthetic public observation", **({} if method == "B3" else {"trace": []})} for _ in selected]}
        package = {"status": "ready", "blocked": False, "model_payload": payload,
            "model_payload_sha256": checksum(payload) if payload is not None else None,
            "host_metadata": {"method": method, "selection_sha256": selection["selection_sha256"],
                "current_policy_sha256": p0, "model_case_order": ids, "cases": [{"case_id": cid} for cid in ids]}}
        package["package_sha256"] = checksum(package)
        write(folder / "feedback.json", package)
        for i, case in enumerate(selected):
            self.logical(f"search/{sid}/parent_{i}", case)
            self.logical(f"search/{sid}/candidate_{i}", reason="invalid_candidate_not_dispatched")
        self.generation(slot, package)
        write(folder / "terminal.json", {**slot, "manifest_sha256": self.mhash, "incumbent_before": p0,
            "generation_parent_sha256": p0, "incumbent_after": p0, "status": "generation_rejected", "generation_status": "invalid_candidate"})

    def generation(self, slot, package):
        sid, task, method = slot["slot_id"], slot["task"], slot["method"]
        source = self.bundle["policies"][task]
        op = self.root / "operations/generation" / sid
        fixture = Generation(op, mode="format")
        folder = self.root / "slots" / sid
        context = {"task": task, "source_bundle_sha256": self.bundle["bundle_sha256"], "parent_policy_sha256": checksum(source)}
        request = read(fixture.folder / "request.body.json")
        request["messages"] = [{"role": "system", "content": "Synthetic no-call system"}, {"role": "user", "content": "Synthetic public task"}]
        raw = json.dumps(request).encode()
        (fixture.folder / "request.body.json").write_bytes(raw)
        (folder / "request.body.json").write_bytes(raw)
        write(folder / "context.json", context)
        metadata = {"task": task, "method": method, "generation_parent_sha256": checksum(source),
            "generation_context_sha256": checksum(context), "request_sha256": evidence.sha(raw), "request_bytes": len(raw),
            "system_sha256": evidence.sha(request["messages"][0]["content"].encode()),
            "user_sha256": evidence.sha(request["messages"][1]["content"].encode()),
            "feedback_model_payload_sha256": checksum(package["model_payload"]),
            "task_context_sha256": self.identity["task_contexts"][task]["context_sha256"]}
        write(folder / "prompt_metadata.json", metadata)
        write(fixture.folder / "claim.json", {"request_sha256": evidence.sha(raw), "context_sha256": checksum(context)})
        mutate(fixture.folder / "result.json", lambda o: o.update(context=context, context_sha256=checksum(context),
            request_sha256=evidence.sha(raw), request_bytes=len(raw), transport_kind="httpx_network"))
        expected = {"context": context, "request_sha256": evidence.sha(raw), "request_bytes": raw,
            "implementation": self.implementation, "implementation_sha256": checksum(self.implementation),
            "model": "gpt-6-astra", "max_tokens": 8192, "reasoning_effort": "high", "outer_timeout_s": 930, "prompt_metadata": metadata}
        command = ["/synthetic/python", "-m", "repro.repair.generation", "--request", str(folder / "request.body.json"),
            "--context", str(folder / "context.json"), "--out", str(fixture.folder), "--base-url", "http://127.0.0.1:18317/v1",
            "--api-key-env", "OPENAI_API_KEY", "--timeout-s", "900", "--run"]
        spec = {"kind": "generation", "operation_id": sid, "command": command, "cwd": str(self.base),
                "log_path": str(op / "process.log"), "artifact_dir": str(fixture.folder), "outer_timeout_s": 930,
                "expected_sha256": checksum({k: v for k, v in expected.items() if k != "request_bytes"})}
        process = {"manifest_sha256": self.mhash, "spec_sha256": checksum(spec), "spec": spec}
        execution = {"manifest_sha256": self.mhash, "operation_id": sid, "pid": 123, "exit_code": 2,
                     "timed_out": False, "wall_s": 2.0}
        write(op / "process.json", process)
        write(op / "execution.json", execution)
        expected.update(process=process, execution=execution)
        audited = evidence.audit_generation(fixture.folder, expected)
        assert audited["valid"], audited
        write(folder / "generation_audit.json", audited)

    def audit(self):
        return report.audit(self.root, self.base)

    def accept_last_slot(self):
        """Replace one synthetic rejection with a complete accepted candidate.

        Every episode remains a fabricated archive; no policy is executed.
        Choosing the final slot avoids inventing subsequent sampler history.
        """
        slot = report.slots()[-1]
        sid, task, method = slot["slot_id"], slot["task"], slot["method"]
        slot_dir = self.root / "slots" / sid
        source = self.bundle["policies"][task]
        candidate = policy(task, self.bundle["bundle_sha256"], checksum(source))
        chash = candidate["candidate_sha256"]
        generation_dir = self.root / "operations/generation" / sid
        raw_dir = generation_dir / "artifact"
        body = read(raw_dir / "response.body")
        body["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = json.dumps({
            "diagnosis": "Synthetic repaired case", "cells": candidate["cells"], "finish": candidate["finish"]})
        write(raw_dir / "response.body", body)
        raw = (raw_dir / "response.body").read_bytes()
        mutate(raw_dir / "response.metadata.json", lambda o: o.update(body_sha256=evidence.sha(raw), body_bytes=len(raw)))
        mutate(raw_dir / "result.json", lambda o: o.update(status="valid_candidate", usable_candidate=True,
            candidate_sha256=chash, error_stage=None, response_sha256=evidence.sha(raw), response_bytes=len(raw)))
        write(raw_dir / "candidate.json", candidate)
        write(raw_dir / "diagnosis.json", {"diagnosis": "Synthetic repaired case"})
        mutate(generation_dir / "execution.json", lambda o: o.update(exit_code=0))
        metadata = read(slot_dir / "prompt_metadata.json")
        request = (slot_dir / "request.body.json").read_bytes()
        expected = {"context": read(slot_dir / "context.json"), "request_sha256": evidence.sha(request), "request_bytes": request,
            "implementation": self.implementation, "implementation_sha256": checksum(self.implementation),
            "model": "gpt-6-astra", "max_tokens": 8192, "reasoning_effort": "high", "outer_timeout_s": 930, "prompt_metadata": metadata,
            "execution": read(generation_dir / "execution.json"), "process": read(generation_dir / "process.json")}
        checked_generation = evidence.audit_generation(raw_dir, expected)
        assert checked_generation["valid"] and checked_generation["usable_candidate"], checked_generation
        checked_generation["artifact_ref"] = expected["process"]["spec"]["artifact_dir"]
        write(slot_dir / "generation_audit.json", checked_generation)
        write(self.root / f"policies/{chash}.json", candidate)
        write(self.root / f"ancestors/{chash}.json", [])
        selection = read(slot_dir / "selection.json")
        chosen = selection["selected_case_ids"]
        candidate_rows = {}
        for case in (c for c in self.cases if c["task"] == task):
            cid = case["case_id"]
            cache_key = report.key(case, chash)
            cache_hash = checksum(cache_key)
            operation = self.root / "operations/evaluation" / cache_hash
            fixture = Episode(operation, task=task, seed=case["seed"], code=candidate["cells"][0]["code"], success=True)
            folder = fixture.folder
            replay = responses(candidate)
            lineage = read(folder / "lineage.json")
            lineage.update(candidate_sha256=chash, source_bundle_sha256=self.bundle["bundle_sha256"])
            binding = dict(candidate_sha256=chash, source_bundle_sha256=self.bundle["bundle_sha256"],
                           lineage_sha256=checksum(lineage), implementation_sha256=checksum(self.implementation))
            protocol = read(folder / "protocol.json")
            protocol.update(**binding, response_sequence_sha256=checksum(replay))
            write(folder / "protocol.json", protocol)
            write(folder / "candidate.json", candidate)
            write(folder / "candidate_responses.json", replay)
            write(folder / "lineage.json", lineage)
            write(folder / "implementation.json", self.implementation)
            write(folder / "attempt.json", {"candidate_sha256": chash, "source_bundle_sha256": self.bundle["bundle_sha256"],
                                            "implementation_sha256": checksum(self.implementation), "seed": case["seed"]})
            for name in ("result.json", "initial.json"):
                mutate(folder / name, lambda o: o.update(**binding, protocol=protocol, response_sequence_sha256=checksum(replay)))
            messages = read(folder / "native_replay/messages.json")
            events = read(folder / "native_replay/openai_events.jsonl", True)
            for i, response in enumerate(replay):
                messages[1 + i * 2] = response
                messages[2 + i * 2]["tool_call_id"] = response["tool_calls"][0]["id"]
                events[2 + i * 3]["call_id"] = response["tool_calls"][0]["id"]
            write(folder / "native_replay/messages.json", messages)
            write(folder / "native_replay/openai_events.jsonl", events, True)
            write(folder / "dispatch.jsonl", [{"index": i + 1, "source_response_sha256": checksum(r),
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}} for i, r in enumerate(replay)], True)
            expected = {**cache_key, "kind": "candidate", "initial": case["initial"],
                "source_bundle_sha256": self.bundle["bundle_sha256"], "source_policy": source, "source_protocol_kind": "repair",
                "implementation": self.implementation, "implementation_sha256": checksum(self.implementation),
                "candidate": candidate, "ancestors": [], "max_episode_steps": 50, "offline_budget_s": 120, "eligible_ref": None}
            command = ["/synthetic/python", "-m", "repro.repair.episode", "--candidate", str(self.root / f"policies/{chash}.json"),
                "--ancestors", str(self.root / f"ancestors/{chash}.json"), "--bundle", str(self.root / "source_bundle.json"),
                "--seed", str(case["seed"]), "--out", str(folder), "--expected-implementation", str(self.root / "implementation.json"), "--run"]
            spec = {"kind": "evaluation", "operation_id": cache_hash, "command": command, "cwd": str(self.base),
                    "log_path": str(operation / "process.log"), "artifact_dir": str(folder), "outer_timeout_s": 150,
                    "expected_sha256": checksum(expected)}
            process = {"manifest_sha256": self.mhash, "spec_sha256": checksum(spec), "spec": spec}
            execution = {"manifest_sha256": self.mhash, "operation_id": cache_hash, "pid": 456, "exit_code": 0,
                         "timed_out": False, "wall_s": 2.0}
            write(operation / "process.json", process)
            write(operation / "execution.json", execution)
            expected.update(process=process, execution=execution)
            checked = evidence.audit_episode(folder, expected)
            assert checked["valid"], checked
            owner = f"search/{sid}/candidate_{chosen.index(cid)}" if cid in chosen else f"final/{task}/{method}/{cid}"
            record = {"cache_key": cache_key, "cache_key_sha256": cache_hash, "expected": expected, "audit": checked,
                      "origin_slot_index": slot["index"] if cid in chosen else 30, "owner_logical_slot": owner,
                      "physical_ref": str(folder), "physical_sha256": checked["artifact_sha256"]}
            write(self.root / f"physical/{cache_hash}.json", record)
            ids = ([f"search/{sid}/candidate_{chosen.index(cid)}"] if cid in chosen else []) + [f"final/{task}/{method}/{cid}"]
            for lid in ids:
                write(self.root / f"logical/{lid}.json", {"logical_id": lid, "manifest_sha256": self.mhash,
                    "state": "audited", "reason": None, "reused": owner != lid,
                    "physical_ref": str(folder), "physical_sha256": checked["artifact_sha256"],
                    "cache_key_sha256": cache_hash, "environment_success": True})
            candidate_rows[cid] = checked
        decision = report.gate([self.rows[cid] for cid in chosen], [candidate_rows[cid] for cid in chosen], selection["regression_case_ids"])
        assert decision["accepted"]
        write(slot_dir / "gate.json", decision)
        mutate(slot_dir / "terminal.json", lambda o: o.update(status="accepted", generation_status="valid_candidate",
                                                               candidate_sha256=chash, incumbent_after=chash))
        mutate(self.root / "finalists.json", lambda o: o[task].update({method: chash}))
        return sid, chash


class RepairReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="repair-report-synthetic-")
        cls.archive = Archive(Path(cls.temp.name))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.restore = []

    def tearDown(self):
        for path, raw in reversed(self.restore):
            if raw is None:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)

    def change(self, path, callback=None, delete=False):
        self.restore.append((path, path.read_bytes() if path.exists() else None))
        if delete:
            path.unlink()
        else:
            mutate(path, callback)

    def invalid(self, result, fragment=None):
        self.assertFalse(result["complete_valid"], result)
        self.assertEqual(result["logical"]["final"]["planned"], 720)
        if fragment:
            self.assertIn(fragment, str(result["errors"]))

    def test_complete_fixed_denominators_reuse_and_source_cost_once(self):
        result = self.archive.audit()
        self.assertTrue(result["complete_valid"], result["errors"])
        self.assertTrue(result["fake"])
        self.assertEqual(result["verified_terminal_slots"], 30)
        self.assertEqual(result["logical"]["final"]["audited"], 720)
        self.assertEqual(result["logical"]["search"]["not_dispatched"], 210)
        self.assertEqual(result["evaluation_cost"]["unique_verified_physical_episodes"], 120)
        self.assertEqual(result["evaluation_cost"]["new_physical_processes"], 0)
        self.assertEqual(result["generation_cost"]["tokens"]["total_tokens"], 840)
        self.assertIsNone(result["generation_cost"]["tokens"]["cached_input_tokens"])
        self.assertEqual(result["source_development_cost_once"], self.archive.bundle["source_development_cost"])
        self.assertEqual(result["confirmation_extra_cost"]["extra_episodes"], 3)
        self.assertEqual(result["methods"]["B0"]["successes"], 117)
        self.assertEqual(result["methods"]["A1"]["tasks"]["PegTransfer"]["successes"], 39)
        self.assertEqual(result["methods"]["A1"]["success_fraction_planned"], 117 / 120)

    def test_missing_final_keeps_denominator_and_cannot_report_success(self):
        case = self.archive.cases[0]
        self.change(self.archive.root / f"logical/final/{case['task']}/A1/{case['case_id']}.json", delete=True)
        result = self.archive.audit()
        self.invalid(result)
        self.assertEqual(result["methods"]["A1"]["tasks"][case["task"]]["verified"], 39)
        self.assertIsNone(result["methods"]["A1"]["tasks"][case["task"]]["success_fraction_planned"])
        self.assertIsNone(result["methods"]["A1"]["success_fraction_planned"])
        self.assertEqual(result["methods"]["B4"]["success_fraction_planned"], 117 / 120)
        self.assertIn("observed; 39/40 verified", report.markdown(result))
        self.assertIn("observed; 119/120 verified", report.markdown(result))
        self.assertIsNone(result["evaluation_cost"]["model_calls"])

    def test_raw_generation_not_serialized_valid_flag_is_authority(self):
        sid = report.slots()[0]["slot_id"]
        self.change(self.archive.root / f"operations/generation/{sid}/artifact/response.body", lambda o: o.update(model="wrong-model"))
        self.invalid(self.archive.audit(), "generation evidence invalid")

    def test_outer_timeout_unknown_cost_does_not_become_zero(self):
        sid = report.slots()[0]["slot_id"]
        self.change(self.archive.root / f"operations/generation/{sid}/execution.json", lambda o: o.update(timed_out=True, exit_code=-9))
        result = self.archive.audit()
        self.invalid(result, "outer timeout")
        self.assertIsNone(result["generation_cost"]["tokens"]["total_tokens"])
        self.assertGreater(result["generation_cost"]["unknown_cost_records"], 0)

    def test_paid_generation_is_reaudited_even_when_terminal_was_never_written(self):
        sid = report.slots()[0]["slot_id"]
        self.change(self.archive.root / f"slots/{sid}/terminal.json", delete=True)
        result = self.archive.audit()
        self.invalid(result)
        self.assertEqual(result["generation_cost"]["verified_records"], 30)
        self.assertEqual(result["generation_cost"]["accounting_only_records"], 1)
        self.assertEqual(result["generation_cost"]["tokens"]["total_tokens"], 840)
        self.assertEqual(result["verified_terminal_slots"], 29)

    def test_logical_verdict_reuse_or_mapping_mutation_rejected(self):
        case = self.archive.cases[0]
        path = self.archive.root / f"logical/final/{case['task']}/B0/{case['case_id']}.json"
        self.change(path, lambda o: o.update(reused=False, environment_success=False))
        self.invalid(self.archive.audit(), "reuse/owner differs")

    def test_changed_original_physical_cannot_hide_behind_cached_audit(self):
        case = self.archive.cases[0]
        self.change(self.archive.base / case["artifact_ref"] / "result.json", lambda o: o.update(environment_success=False))
        self.invalid(self.archive.audit(), "bootstrap evidence invalid")

    def test_snapshot_cannot_include_future_or_foreign_policy_feedback(self):
        sid = report.slots()[0]["slot_id"]
        self.change(self.archive.root / f"slots/{sid}/snapshot.json", lambda o: o["physical_refs"].reverse())
        self.invalid(self.archive.audit(), "snapshot includes future/foreign")

    def test_claimed_acceptance_without_generation_and_gate_cannot_change_finalists(self):
        sid = report.slots()[0]["slot_id"]
        self.change(self.archive.root / f"slots/{sid}/terminal.json", lambda o: o.update(status="accepted", incumbent_after="9" * 64))
        self.invalid(self.archive.audit(), "disposition differs")

    def test_generation_launch_command_is_not_self_authorizing(self):
        sid = report.slots()[0]["slot_id"]
        def tamper(o):
            o["spec"]["command"][1:3] = ["-m", "unreviewed.runner"]
            o["spec_sha256"] = checksum(o["spec"])
        self.change(self.archive.root / f"operations/generation/{sid}/process.json", tamper)
        self.invalid(self.archive.audit(), "launch command differs")

    def test_extra_logical_record_or_stop_prevents_complete_claim(self):
        path = self.archive.root / "logical/unplanned.json"
        self.restore.append((path, None))
        write(path, {"logical_id": "unplanned", "environment_success": True})
        self.invalid(self.archive.audit(), "unexpected")

    def test_extra_terminal_or_persistent_stop_is_not_a_complete_campaign(self):
        extra = self.archive.root / "slots/unplanned/terminal.json"
        self.restore.append((extra, None))
        write(extra, {"status": "accepted"})
        self.invalid(self.archive.audit(), "unexpected")
        extra.unlink()
        stop = self.archive.root / "stop.json"
        self.restore.append((stop, None))
        write(stop, {"manifest_sha256": self.archive.mhash, "reason": "synthetic-stop"})
        self.invalid(self.archive.audit(), "campaign stopped")

    def test_transport_failure_consumes_slot_without_inventing_token_cost(self):
        with tempfile.TemporaryDirectory(prefix="repair-report-transport-") as target:
            destination = Path(target) / "archive"
            shutil.copytree(self.archive.base, destination)
            root = destination / "suite"
            slot = report.slots()[0]
            sid = slot["slot_id"]
            operation = root / "operations/generation" / sid
            folder = operation / "artifact"
            for name in ("response.body", "response.metadata.json"):
                (folder / name).unlink()
            mutate(folder / "result.json", lambda o: o.update(status="transport_error", error_stage="transport",
                response_model=None, response_id=None, provider_usage=None, tokens=None, response_body_complete=False,
                response_body_archived=False, response_bytes=None, response_sha256=None, provider_reply_received=False, http_status=None))
            context, metadata = read(root / f"slots/{sid}/context.json"), read(root / f"slots/{sid}/prompt_metadata.json")
            raw = (root / f"slots/{sid}/request.body.json").read_bytes()
            expected = dict(context=context, request_sha256=evidence.sha(raw), request_bytes=raw,
                implementation=self.archive.implementation, implementation_sha256=checksum(self.archive.implementation),
                model="gpt-6-astra", max_tokens=8192, reasoning_effort="high", outer_timeout_s=930, prompt_metadata=metadata,
                process=read(operation / "process.json"), execution=read(operation / "execution.json"))
            checked = evidence.audit_generation(folder, expected)
            self.assertTrue(checked["valid"], checked)
            checked["artifact_ref"] = expected["process"]["spec"]["artifact_dir"]
            write(root / f"slots/{sid}/generation_audit.json", checked)
            mutate(root / f"slots/{sid}/terminal.json", lambda o: o.update(generation_status="transport_error"))
            for i in range(7):
                mutate(root / f"logical/search/{sid}/candidate_{i}.json", lambda o: o.update(reason="transport_error_not_dispatched"))
            result = report.audit(root, destination)
            self.assertTrue(result["complete_valid"], result["errors"])
            self.assertEqual(result["generation_cost"]["unknown_cost_records"], 1)
            self.assertEqual(result["generation_cost"]["known_token_totals"]["total_tokens"], 812)
            self.assertIsNone(result["generation_cost"]["tokens"]["total_tokens"])

    def test_gate_uses_backend_gain_regression_and_access_separately(self):
        parent = []
        candidate = []
        for i in range(7):
            row = dict(task="PegTransfer", seed=i, case_id=f"c{i}", policy_sha256="p0", environment_identity="env",
                       observation_identity="obs", initial_identity=f"initial{i}", valid=True,
                       env_steps=4, environment_success=i != 4, policy_violation=False, access_violation=False)
            parent.append(row)
            candidate.append(dict(row, policy_sha256="new", environment_success=True, policy_exception=True))
        decided = report.gate(parent, candidate, [f"c{i}" for i in range(4)])
        self.assertTrue(decided["accepted"])
        candidate[0]["environment_success"] = False
        self.assertFalse(report.gate(parent, candidate, [f"c{i}" for i in range(4)])["accepted"])
        candidate[0].update(environment_success=True, access_violation=True)
        self.assertFalse(report.gate(parent, candidate, [f"c{i}" for i in range(4)])["valid"])

    def test_report_does_not_import_execution_code(self):
        command = "import sys; from scripts import report_repair_suite; assert not any(n.startswith(('pyrualean', 'pybullet', 'httpx', 'repro.repair.suite', 'repro.repair.production', 'repro.repair.generation', 'repro.repair.episode')) for n in sys.modules)"
        result = subprocess.run([sys.executable, "-c", command], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_portable_copy_reaudits_local_bytes_with_original_provenance_paths(self):
        with tempfile.TemporaryDirectory(prefix="repair-report-copy-") as target:
            destination = Path(target) / "archive"
            shutil.copytree(self.archive.base, destination)
            result = report.audit(destination / "suite", destination)
            self.assertTrue(result["complete_valid"], result["errors"])
            self.assertEqual(result["methods"]["B0"]["successes"], 117)

    def test_complete_accepted_candidate_lineage_gate_and_final_reuse(self):
        with tempfile.TemporaryDirectory(prefix="repair-report-accepted-") as target:
            destination = Path(target) / "archive"
            shutil.copytree(self.archive.base, destination)
            fixture = copy.copy(self.archive)
            fixture.base, fixture.root = destination, destination / "suite"
            sid, chash = fixture.accept_last_slot()
            result = fixture.audit()
            self.assertTrue(result["complete_valid"], result["errors"])
            self.assertEqual(result["terminal_statuses"]["accepted"], 1)
            self.assertEqual(result["methods"]["B4"]["tasks"]["PegTransfer"]["successes"], 40)
            self.assertEqual(result["evaluation_cost"]["unique_verified_physical_episodes"], 160)
            self.assertEqual(result["evaluation_cost"]["new_physical_processes"], 40)
            mutate(fixture.root / f"slots/{sid}/gate.json", lambda o: o.update(accepted=False))
            self.invalid(fixture.audit(), "gate differs")

    def test_cli_refuses_partial_final_and_writing_inside_suite(self):
        case = self.archive.cases[0]
        self.change(self.archive.root / f"logical/final/{case['task']}/A1/{case['case_id']}.json", delete=True)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            report.main(["--suite", str(self.archive.root), "--out", str(self.archive.base / "partial.json"),
                         "--archive-root", str(self.archive.base)])
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            report.main(["--suite", str(self.archive.root), "--out", str(self.archive.root / "unsafe.json"), "--allow-partial"])


if __name__ == "__main__":
    unittest.main()
