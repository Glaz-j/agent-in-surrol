"""Freeze first-round generation requests and execute each once with a watchdog.

Independent synthesis, profile-guided synthesis, generic robustness and explicit
variation specification share the same objective, parent and static contract.
All generated candidates are retained; no validation repair or provider retry.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from repro.repair.candidate import ALLOWED_MODULES, STATIC_CHECK_LIMITATIONS, STATIC_CHECK_VERSION, _CASE_NAMES, _FORBIDDEN
from repro.repair.generation import MODEL, SUBMIT_CANDIDATE_TOOL, TOOL_CHOICE, validate_request
from repro.repair.prompts import API_MARKER, CARD_MARKER, CARD_PREFIXES, SYSTEM

TASKS = ("NeedlePick", "PegTransfer", "BiPegTransfer")
METHODS = ("independent", "profile", "generic_robust", "specified_robust")
OBJECTIVE = """Create a reusable program that preserves task success and reduces actual
simulator actions and tip travel. Prefer reliable completion over an early exit.
Measure efficiency on successful completion: failure with fewer steps is not a
speedup. Use live public observations. Existing primitives already stop when
their target tolerance is met; reducing only their maximum step count need not
reduce execution time. You may optimize motion geometry, tolerances, step
allocation and control flow. Keep the original native 50-step horizon.
"""
EXTRA = {
    "independent": "No execution profile is supplied. Inspect the original code and API.",
    "profile": "Use the supplied public execution profile to identify avoidable work and failures.",
    "generic_robust": "Use the supplied public execution profile. Make the program robust to reasonable changes in scene geometry and imperfect action execution.",
    "specified_robust": "Use the supplied public execution profile. In addition to normal execution, deployment includes initial manipulation geometry translated +2 mm along world x (needle and goal, or entire peg board/blocks and goal), and a separate condition with translational action gain 0.5 at zero-based environment steps 6 through 11, then normal gain. Rotation and jaw commands remain normal. Handle these variations using observed progress and current geometry; do not branch on a case identity or hard-code old scene coordinates.",
}


def public_context(bundle, task):
    folder = ROOT / "runs/astra-paired-pilot-20261107" / f"{task}_s0_cells/runtime"
    prompt_raw, protocol_raw = (folder / "prompt.txt").read_bytes(), (folder / "protocol.json").read_bytes()
    source = bundle["policies"][task]
    if hashlib.sha256(protocol_raw).hexdigest() != source["source_evidence_sha256"]["runtime/protocol.json"]:
        raise ValueError("source protocol hash")
    if hashlib.sha256(prompt_raw).hexdigest() != json.loads(protocol_raw)["prompt_sha256"]:
        raise ValueError("source prompt hash")
    prompt = prompt_raw.decode("utf-8")
    if prompt.count(API_MARKER) != 1 or prompt.count(CARD_MARKER) != 1:
        raise ValueError("source prompt boundaries")
    api = prompt[prompt.index(API_MARKER):prompt.index(CARD_MARKER)]
    card = "\n".join(line for line in prompt.split(CARD_MARKER)[1].splitlines() if line.startswith(CARD_PREFIXES))
    return api + "\n# Static task card\n" + card


def public_profiles(calibration, task, max_bytes=16000):
    """Structured public-state summaries only; no expert actions or host IDs."""
    report = read(calibration / "audit.json")
    if not report["complete_valid"]:
        raise ValueError("calibration must pass independent audit before generation")
    source_root = ROOT / "runs/efficiency-calibration-v1-20261112"
    cases = []
    evidence = {}
    for row in report["episodes"]:
        if row["task"] != task or row["policy"] != "p0":
            continue
        folder = source_root / row["id"]
        result = read(folder / "result.json")
        if hashlib.sha256((folder / "result.json").read_bytes()).hexdigest() != row["result_sha256"]:
            raise ValueError("audited result changed")
        raw = (folder / "public_trace.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != result["evidence_sha256"]["public_trace.json"]:
            raise ValueError("audited trace changed")
        events = []
        for event in json.loads(raw):
            if event["name"] == "view_env_state":
                continue
            returned = event.get("returned", {}).get("log", {}).get("result", {})
            events.append({"primitive": event["name"],
                           "steps_used": event["after"][0]["step"] - event["before"][0]["step"],
                           "outcome": {key: returned[key] for key in ("reached", "final_dist", "angle_reached", "grasp_constraint", "jaws_blocked") if key in returned},
                           "after": [{key: arm[key] for key in ("arm", "step", "steps_left", "holding", "goal_dist", "jaw_opening", "success")} for arm in event["after"]]})
        cases.append({"success": row["success"], "env_steps": row["env_steps"], "events": events})
        evidence[row["id"]] = {"result_sha256": row["result_sha256"], "public_trace_sha256": hashlib.sha256(raw).hexdigest()}
    if len(cases) != 12:
        raise ValueError("expected all twelve P0 calibration cases per task")
    # Keep complete cases in a declared uniform sample; never split JSON or
    # select by desired outcome. Identical feedback is used by all three arms.
    indices = list(range(len(cases)))
    while True:
        payload = {"cases": [cases[index] for index in indices], "omitted_cases": len(cases)-len(indices)}
        if len(json.dumps(payload, separators=(",", ":")).encode()) <= max_bytes:
            return payload, {"evidence": evidence, "selected_indices": indices, "cap_utf8_bytes": max_bytes}
        if len(indices) <= 1:
            raise ValueError("single case exceeds profile cap")
        count = len(indices)-1
        indices = [round(i*(len(cases)-1)/(count-1)) for i in range(count)] if count > 1 else [0]


def prepare(out, calibration, replicates):
    bundle = read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    contract = {"static_check_version": STATIC_CHECK_VERSION, "static_checker_limits": STATIC_CHECK_LIMITATIONS,
                "native_allowed_computation_modules": sorted(ALLOWED_MODULES),
                "forbidden_policy_names_and_attributes": sorted(_FORBIDDEN),
                "forbidden_case_identity_names": sorted(_CASE_NAMES)}
    plan = {"schema": "efficiency-generation-v1", "model": MODEL, "replicates": replicates,
            "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "source_bundle_sha256": bundle["bundle_sha256"], "slots": [],
            "note": "Development candidates only; all attempts count. Profile byte cap is not a token cap."}
    for replicate in range(replicates):
        for task in TASKS:
            context = {"task": task, "source_bundle_sha256": bundle["bundle_sha256"],
                       "parent_policy_sha256": digest(bundle["policies"][task])}
            feedback, provenance = public_profiles(calibration, task)
            # Rotate order across tasks/replicates to reduce systematic cache
            # and time-order differences. Actual provider usage is authoritative.
            offset = (TASKS.index(task)+replicate) % len(METHODS)
            for method in METHODS[offset:] + METHODS[:offset]:
                slot = f"{task}_{method}_r{replicate}"
                parent = {"representation": "unchanged original assistant sequence", "responses": bundle["policies"][task]["responses"]}
                user = OBJECTIVE + "\n" + EXTRA[method] + "\n\n" + public_context(bundle, task)
                user += "\n\nOriginal program:\n" + json.dumps(parent, ensure_ascii=False)
                if method != "independent":
                    user += "\n\nPublic execution profiles:\n" + json.dumps(feedback, ensure_ascii=False, separators=(",", ":"))
                request = {"model": MODEL, "reasoning_effort": "high", "max_tokens": 8192,
                           "stream": False, "n": 1, "messages": [
                               {"role": "system", "content": SYSTEM + "\nStatic contract:\n" + json.dumps(contract)},
                               {"role": "user", "content": user}],
                           "tools": [SUBMIT_CANDIDATE_TOOL], "tool_choice": TOOL_CHOICE}
                raw = json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode()
                validate_request(raw)
                folder = out / "requests" / slot
                folder.mkdir(parents=True, exist_ok=False)
                (folder / "request.body").write_bytes(raw)
                write_new(folder / "context.json", context)
                write_new(folder / "feedback_provenance.json", provenance if method != "independent" else {})
                plan["slots"].append({"id": slot, "task": task, "method": method, "replicate": replicate,
                                      "request_sha256": hashlib.sha256(raw).hexdigest(), "context_sha256": digest(context)})
    plan["sha256"] = digest(plan)
    write_new(out / "manifest.json", plan)
    return plan


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--calibration", type=Path, default=ROOT / "results/efficiency-recovery-20261112/calibration")
    p.add_argument("--replicates", type=int, default=2)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        manifest = read(out / "manifest.json") if (out / "manifest.json").exists() else prepare(out, args.calibration, args.replicates)
        if manifest["sha256"] != digest({k: v for k, v in manifest.items() if k != "sha256"}):
            raise ValueError("generation manifest changed")
        if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != manifest["generator_sha256"]:
            raise ValueError("generator changed after freeze")
        if not args.run:
            print(json.dumps({"prepared": len(manifest["slots"]), "sha256": manifest["sha256"]}))
            return
        for slot in manifest["slots"]:
            folder, request = out / "attempts" / slot["id"], out / "requests" / slot["id"]
            if hashlib.sha256((request / "request.body").read_bytes()).hexdigest() != slot["request_sha256"] or digest(read(request / "context.json")) != slot["context_sha256"]:
                raise ValueError("frozen generation request changed")
            if (folder / "process.json").exists():
                continue  # Failed attempts consume their slot too; never retry.
            if folder.exists():
                raise RuntimeError("unclassified prior generation; inspect process before continuing")
            command = [sys.executable, str(ROOT / "scripts/run_with_local_proxy.py"), "repro.repair.generation",
                       "--request", str(request / "request.body"), "--context", str(request / "context.json"),
                       "--out", str(folder / "generation"), "--run"]
            process = run_process(command, ROOT, folder / "process.log", 930)
            write_new(folder / "process.json", process)
            path = folder / "generation/result.json"
            result = read(path) if path.exists() else {}
            print(json.dumps({"id": slot["id"], "status": result.get("status", "incomplete"),
                              "tokens": result.get("tokens"), "process": process}), flush=True)
            if process["timed_out"] or result.get("status") in ("transport_error", "http_error", "integrity_error", "generation_error"):
                raise RuntimeError("provider/infrastructure failure retained; inspect before dispatching more slots")


if __name__ == "__main__":
    main()
