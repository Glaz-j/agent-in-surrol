"""Matched-cap feedback screening: four selectors, two PegTransfer generations.

This initial task has both successful and failed P0 calibration episodes. Other
tasks with no failed calibration cases cannot support this contrastive pilot.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from repro.repair.candidate import ALLOWED_MODULES, STATIC_CHECK_LIMITATIONS, STATIC_CHECK_VERSION, _CASE_NAMES, _FORBIDDEN
from repro.repair.generation import MODEL, SUBMIT_CANDIDATE_TOOL, TOOL_CHOICE, validate_request
from repro.repair.prompts import SYSTEM
from efficiency_candidates import public_context, OBJECTIVE
from feedback_selection import METHODS, public_case, select, encode


def sources():
    paths = (Path(__file__), ROOT / "scripts/feedback_selection.py", ROOT / "scripts/efficiency_candidates.py")
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def load_cases(task):
    audit_path = ROOT / "results/efficiency-recovery-20261112/calibration/audit.json"
    report = read(audit_path)
    if not report["complete_valid"]:
        raise ValueError("audited calibration required")
    cases, evidence = [], []
    for row in report["episodes"]:
        if row["task"] != task or row["policy"] != "p0":
            continue
        folder = ROOT / "runs/efficiency-calibration-v1-20261112" / row["id"]
        result_raw, trace_raw = (folder / "result.json").read_bytes(), (folder / "public_trace.json").read_bytes()
        if hashlib.sha256(result_raw).hexdigest() != row["result_sha256"]:
            raise ValueError("audited result changed")
        if hashlib.sha256(trace_raw).hexdigest() != json.loads(result_raw)["evidence_sha256"]["public_trace.json"]:
            raise ValueError("audited public trace changed")
        cases.append(public_case(json.loads(trace_raw), row["success"]))
        evidence.append({"example": len(cases)-1, "id": row["id"], "result_sha256": row["result_sha256"],
                         "trace_sha256": hashlib.sha256(trace_raw).hexdigest()})
    if len(cases) != 12:
        raise ValueError("expected complete task calibration")
    return cases, {"audit_sha256": hashlib.sha256(audit_path.read_bytes()).hexdigest(), "cases": evidence}


def prepare(out):
    task = "PegTransfer"
    bundle = read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    cases, evidence = load_cases(task)
    contract = {"static_check_version": STATIC_CHECK_VERSION, "static_checker_limits": STATIC_CHECK_LIMITATIONS,
                "native_allowed_computation_modules": sorted(ALLOWED_MODULES),
                "forbidden_policy_names_and_attributes": sorted(_FORBIDDEN),
                "forbidden_case_identity_names": sorted(_CASE_NAMES)}
    plan = {"schema": "feedback-generation-v1", "model": MODEL, "replicates": 2,
            "source_bundle_sha256": bundle["bundle_sha256"], "implementation": sources(), "slots": [],
            "feedback_cap_utf8_bytes": 8192, "feedback_source": evidence,
            "note": "Development only; matched byte ceilings, measured tokens; no per-case candidate selection."}
    for replicate in range(2):
        for method in METHODS[replicate:] + METHODS[:replicate]:
            feedback, selection = select(cases, method, 8192)
            context = {"task": task, "source_bundle_sha256": bundle["bundle_sha256"],
                       "parent_policy_sha256": digest(bundle["policies"][task])}
            user = OBJECTIVE + "\nUse the supplied public execution feedback to improve this reusable program. "
            user += "Example numbers only link historical observations; they are not deployment identifiers.\n"
            user += public_context(bundle, task)
            user += "\n\nOriginal program:\n" + json.dumps({"responses": bundle["policies"][task]["responses"]})
            user += "\n\nPublic execution feedback:\n" + encode(feedback).decode("utf-8")
            request = {"model": MODEL, "reasoning_effort": "high", "max_tokens": 8192,
                       "stream": False, "n": 1, "messages": [
                           {"role": "system", "content": SYSTEM + "\nStatic contract:\n" + json.dumps(contract)},
                           {"role": "user", "content": user}],
                       "tools": [SUBMIT_CANDIDATE_TOOL], "tool_choice": TOOL_CHOICE}
            raw = encode(request)
            validate_request(raw)
            slot = f"{task}_feedback_{method}_r{replicate}"
            folder = out / "requests" / slot
            folder.mkdir(parents=True, exist_ok=False)
            (folder / "request.body").write_bytes(raw)
            write_new(folder / "context.json", context)
            write_new(folder / "feedback.json", feedback)
            write_new(folder / "selection.json", selection)
            plan["slots"].append({"id": slot, "task": task, "method": "feedback_"+method, "replicate": replicate,
                                  "request_sha256": hashlib.sha256(raw).hexdigest(), "context_sha256": digest(context),
                                  "selection_sha256": digest(selection), "feedback_sha256": digest(feedback)})
    plan["sha256"] = digest(plan)
    write_new(out / "manifest.json", plan)
    return plan


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        plan = read(out / "manifest.json") if (out / "manifest.json").exists() else prepare(out)
        if plan["sha256"] != digest({k:v for k,v in plan.items() if k != "sha256"}) or sources() != plan["implementation"]:
            raise ValueError("frozen manifest/implementation changed")
        if not args.run:
            print(json.dumps({"prepared": len(plan["slots"]), "sha256": plan["sha256"]}))
            return
        for slot in plan["slots"]:
            request, folder = out / "requests" / slot["id"], out / "attempts" / slot["id"]
            if hashlib.sha256((request / "request.body").read_bytes()).hexdigest() != slot["request_sha256"]:
                raise ValueError("request changed")
            for name in ("context", "selection", "feedback"):
                if digest(read(request / f"{name}.json")) != slot[name+"_sha256"]:
                    raise ValueError(name + " changed")
            if (folder / "process.json").exists():
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect process before continuation")
            command = [sys.executable, str(ROOT / "scripts/run_with_local_proxy.py"), "repro.repair.generation",
                       "--request", str(request / "request.body"), "--context", str(request / "context.json"),
                       "--out", str(folder / "generation"), "--run"]
            process = run_process(command, ROOT, folder / "process.log", 930)
            write_new(folder / "process.json", process)
            result = read(folder / "generation/result.json") if (folder / "generation/result.json").exists() else {}
            print(json.dumps({"id": slot["id"], "status": result.get("status"), "tokens": result.get("tokens"),
                              "process": process}), flush=True)
            if process["timed_out"] or result.get("status") not in ("valid_candidate", "invalid_candidate"):
                raise RuntimeError("infrastructure failure retained; inspect before further requests")


if __name__ == "__main__":
    main()
