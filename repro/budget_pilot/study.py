"""Freeze and run 20 paired native episodes for a fixed high/low quality pilot."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

from repro.online_methods.gepa_adapter import write_new
from repro.online_methods.study import TASKS, digest, read, sha

ROOT = Path(__file__).resolve().parents[2]


def sources():
    paths = [*Path(__file__).parent.glob("*.py"), *(ROOT / "repro/online_methods").glob("*.py"),
             ROOT / "scripts/run_with_local_proxy.py", ROOT / "repro/paired/process_watchdog.py"]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


def freeze(out, exposure):
    from repro.confirmation.protocol import implementation
    check = read(exposure)
    if not check["no_matching_local_metadata"] or check["range_start"] > 860003 or check["range_stop_exclusive"] <= 860003:
        raise ValueError("pilot scene not covered by clean exposure check")
    cases = []
    for i, task in enumerate(TASKS):
        for effort in (("high", "low") if i % 2 == 0 else ("low", "high")):
            cases.append({"id": f"{task}_s860003_{effort}", "task": task, "seed": 860003,
                          "condition": "clean", "split": "budget_development", "effort": effort})
    value = {"schema": "native-fixed-budget-pilot-v1", "sources": sources(), "native_implementation": implementation(),
             "cases": cases, "limits": {"episodes": 20, "model_calls_per_episode": 40, "native_timeout_s": 900,
                                         "outer_timeout_s": 930, "requested_max_tokens": 8192},
             "selection": "ten tasks, one previously unrecorded development seed, paired high/low with alternating order",
             "source_programs": None, "prompt_appendix": "", "router": None,
             "upstream_output_limit_verified": False, "upstream_retry_attempt_count_known": False,
             "failure_policy": "keep every attempt; stop on infrastructure/provider faults; no automatic retry or replacement",
             "timing": "environment verdict after step and native agent return measured separately; historical background workload remains, no causal speed claim",
             "gate": "No paired new environment or protocol failures; low has at least 10% fewer total output tokens, no more model calls or total input tokens. Passing only admits a separate larger screen; it does not establish noninferiority or actual bill savings. Cache buckets and every attempt remain reported.",
             "gepa_budget": "independent of pilot; existing GEPA 13 evaluations/1 reflection remain charged to original 50/4 caps",
             "exposure": {"path": str(Path(exposure).resolve().relative_to(ROOT).as_posix()), "sha256": sha(exposure),
                          "files_inspected": check["files_inspected"], "inventory_sha256": check["inventory_sha256"],
                          "scope": check["scope"]}}
    value["sha256"] = digest(value)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    write_new(Path(out), value)
    return value


def validate(path):
    from repro.confirmation.protocol import implementation
    value = read(path)
    if value["sha256"] != digest({k: v for k, v in value.items() if k != "sha256"}):
        raise ValueError("pilot freeze changed")
    if value["sources"] != sources() or value["native_implementation"] != implementation():
        raise ValueError("frozen implementation changed")
    if len(value["cases"]) != 20 or value["limits"]["episodes"] != 20:
        raise ValueError("pilot matrix changed")
    return value


def run(freeze_path, out):
    from repro.paired.process_watchdog import run_process
    freeze_path = Path(freeze_path).resolve()
    value = validate(freeze_path)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "freeze.json", value)
    rows = []
    status = "interrupted"
    try:
        for case in value["cases"]:
            validate(freeze_path)
            folder = out / case["id"]
            folder.mkdir()
            dispatch = folder / "dispatch.json"
            write_new(dispatch, {"case": case, "freeze": str(freeze_path)})
            write_new(folder / "host_load.json", {"loadavg_before": list(os.getloadavg()) if hasattr(os, "getloadavg") else None})
            row = {"case": case, "status": "claimed", "result_sha256": None, "provider_failed": None}
            rows.append(row)
            command = [sys.executable, str(ROOT / "scripts/run_with_local_proxy.py"),
                       "repro.budget_pilot.episode", "--dispatch", str(dispatch), "--out", str(folder / "episode")]
            process = run_process(command, ROOT, folder / "process.log", value["limits"]["outer_timeout_s"])
            write_new(folder / "process.json", process)
            result_path = folder / "episode/result.json"
            if process["timed_out"] or not result_path.is_file():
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
        write_new(out / "summary.json", {"schema": "native-fixed-budget-pilot-summary-v1", "status": status,
                  "freeze_sha256": value["sha256"], "attempts": rows, "automatic_replacements": 0})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["freeze", "run"])
    parser.add_argument("--out", required=True)
    parser.add_argument("--exposure")
    parser.add_argument("--freeze")
    args = parser.parse_args()
    if args.mode == "freeze":
        print(json.dumps({"sha256": freeze(args.out, args.exposure)["sha256"]}))
    else:
        run(args.freeze, args.out)


if __name__ == "__main__":
    main()
