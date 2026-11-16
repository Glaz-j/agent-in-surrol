"""Freeze a fixed-low screen after auditing both development branches."""
from __future__ import annotations

import argparse
import itertools
import json
import os
from pathlib import Path
import random
import sys

from repro.online_methods.study import ROOT, TASKS, read, sha, digest
from repro.online_methods.gepa_adapter import write_new, candidate_text

PILOT_AUDIT = "results/native-budget-pilot-v1-20261116/audit.json"
GEPA_AUDIT = "results/online-gepa-development-v2-20261116/audit.json"


def sources():
    paths = [*Path(__file__).parent.glob("*.py"), *(ROOT / "repro/online_methods").glob("*.py"),
             *(ROOT / "repro/budget_pilot").glob("*.py"),
             ROOT / "scripts/run_with_local_proxy.py", ROOT / "repro/paired/process_watchdog.py"]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


def matrix(methods):
    scenes = [(task, seed) for task in TASKS for seed in (860010, 860011, 860012)]
    random.Random(20261116).shuffle(scenes)
    orders = list(itertools.permutations(methods))
    cases = []
    for index, (task, seed) in enumerate(scenes):
        for position, method in enumerate(orders[index % len(orders)]):
            cases.append({"id": f"{task}_s{seed}_{method}", "task": task, "seed": seed,
                          "condition": "clean", "split": "independent_screen", "method": method,
                          "scene_block": index, "within_block_position": position})
    return cases


def freeze(out):
    from repro.confirmation.protocol import implementation
    from scripts.audit_budget_pilot import audit as audit_pilot
    from scripts.audit_gepa_development import audit as audit_gepa
    pilot = audit_pilot(ROOT / "results/native-budget-pilot-v1-20261116/protocol.json", ROOT / "runs/native-budget-pilot-v1-20261116")
    gepa = audit_gepa(ROOT / "results/online-gepa-development-v2-20261116/protocol.json", ROOT / "runs/online-gepa-development-v2-20261116")
    if pilot != read(ROOT / PILOT_AUDIT) or gepa != read(ROOT / GEPA_AUDIT):
        raise ValueError("published development audits differ from raw evidence")
    if not pilot["gate_passed"]:
        raise ValueError("fixed low did not pass its development gate")
    methods = {"native_high": {"effort": "high", "candidate": {"operating_policy": ""}},
               "native_low": {"effort": "low", "candidate": {"operating_policy": ""}}}
    # A passed gate permits, but does not require, more research spending.
    # The completed GEPA pilot has only a 2-call saving with higher output usage.
    # Preserve its original gate verdict rather than relabeling it a failed study.
    original = read(ROOT / "results/online-gepa-development-v1-20261116/protocol.json")
    reserved = {(c["task"], c["seed"]) for c in original["cases"] if c["split"] == "screen"}
    cases = matrix(methods)
    if {(c["task"], c["seed"]) for c in cases} != reserved:
        raise ValueError("screen differs from the previously reserved scenes")
    value = {"schema": "online-common-baseline-screen-v1", "methods": methods, "cases": cases,
             "sources": sources(), "native_implementation": implementation(),
             "development_audits": {p: sha(ROOT / p) for p in (PILOT_AUDIT, GEPA_AUDIT)},
             "gepa_development_gate_passed": gepa["gate_passed"], "gepa_admitted": False,
             "gepa_screen_deferred": "37 to 35 development calls, but output 3496 to 4461 and uncached input 53809 to 144829; insufficient overall efficiency evidence to justify another 30-scene arm now; original gate verdict unchanged",
             "new_episodes": len(cases),
             "seeds": [860010, 860011, 860012], "scene_order_seed": 20261116,
             "order": "shuffle 30 scene blocks before execution; cycle all arm permutations; execute each matched scene block serially",
             "limits": {"model_calls_per_episode": 40, "native_timeout_s": 900,
                        "outer_timeout_s": 930, "requested_max_tokens": 8192},
             "selection": "previously reserved screen scenes; no new optimizer or prompt editing during screening",
             "seed_provenance": {"parent_protocol_sha256": sha(ROOT / "results/online-gepa-development-v1-20261116/protocol.json"),
                                 "original_exposure": original["exposure"],
                                 "scope": "Reserved before GEPA optimization; excluded from its allowed evaluation partition. No claim about deleted history or other machines."},
             "gate": {"quality": "zero newly lost environment or protocol outcomes relative to the matched native_high episodes",
                      "calls": "at least 10 percent fewer total model calls OR at least 10 percent fewer total output tokens without increasing total model calls or total input tokens",
                      "cost": "report uncached, cached and output separately; componentwise non-increase guarantees no greater linear reported-token cost for nonnegative prices, with strict savings only when a decreased bucket has positive price; provider-internal costs remain unknown",
                      "timing": "report all-attempt times and matched deltas, goal and fixed-horizon panels separately; small-sample/background-service limitations retained",
                      "expansion": "passing is a development signal, not noninferiority proof; no automatic fusion or final 100-scene execution"},
             "failure_policy": "retain every attempt and stop on infrastructure/provider fault; no automatic retry, resampling or missing-cell replacement",
             "new_router": False, "fusion_arm": False, "upstream_hard_token_cap_verified": False}
    value["sha256"] = digest(value)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    write_new(Path(out), value)
    return value


def validate(path):
    from repro.confirmation.protocol import implementation
    value = read(path)
    if value["sha256"] != digest({k: v for k, v in value.items() if k != "sha256"}):
        raise ValueError("screen freeze changed")
    if value["sources"] != sources() or value["native_implementation"] != implementation():
        raise ValueError("screen implementation changed")
    if value["cases"] != matrix(value["methods"]) or len(value["cases"]) != value["new_episodes"]:
        raise ValueError("screen matrix changed")
    for relative, checksum in value["development_audits"].items():
        if sha(ROOT / relative) != checksum:
            raise ValueError("development qualification changed")
    return value


def run(path, out):
    from repro.paired.process_watchdog import run_process
    path, out = Path(path).resolve(), Path(out).resolve()
    frozen = validate(path)
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "freeze.json", frozen)
    rows, status = [], "interrupted"
    try:
        for case in frozen["cases"]:
            validate(path)
            folder = out / case["id"]
            folder.mkdir()
            dispatch = folder / "dispatch.json"
            write_new(dispatch, {"case": case, "freeze": str(path)})
            write_new(folder / "host_load.json", {"loadavg_before": list(os.getloadavg()) if hasattr(os, "getloadavg") else None})
            row = {"case": case, "status": "claimed", "result_sha256": None}
            rows.append(row)
            command = [sys.executable, str(ROOT / "scripts/run_with_local_proxy.py"),
                       "repro.online_screen.episode", "--dispatch", str(dispatch), "--out", str(folder / "episode")]
            process = run_process(command, ROOT, folder / "process.log", frozen["limits"]["outer_timeout_s"])
            write_new(folder / "process.json", process)
            result_path = folder / "episode/result.json"
            if process["timed_out"] or not result_path.exists():
                row["status"] = "outer_failure"
                break
            result = read(result_path)
            row.update(status=result["status"], result_sha256=sha(result_path), success=result["success"],
                       model_calls=result.get("model_calls"), provider_failed=result["provider_failed"],
                       infrastructure_failed=result["infrastructure_failed"])
            print(json.dumps({"case": case["id"], **{k: v for k, v in row.items() if k != "case"}}), flush=True)
            if result["provider_failed"] or result["infrastructure_failed"] or process["exit_code"] != 0:
                break
        else:
            status = "completed"
    finally:
        write_new(out / "summary.json", {"schema": "online-common-baseline-screen-summary-v1", "status": status,
                  "freeze_sha256": frozen["sha256"], "attempts": rows, "automatic_replacements": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["freeze", "run"])
    parser.add_argument("--freeze")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.mode == "freeze":
        print(json.dumps({"sha256": freeze(args.out)["sha256"]}))
    else:
        run(args.freeze, args.out)
