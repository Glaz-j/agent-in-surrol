"""Ten-task bounded development: five methods, known seed, no test exposure."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

from repro.paired.suite import source_identity, TASKS
from repro.paired.process_watchdog import run_process
from . import METHODS
from .transport import encode, write_new

ROOT = Path(__file__).resolve().parents[2]


def sources():
    identity = source_identity(ROOT)
    extra = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(Path(__file__).parent.glob("*.py"))}
    for name in ("repro/deployment/measurement.py", "repro/deployment/program.py",
                 "repro/efficiency/scenarios.py", "repro/stress/scenarios.py",
                 "repro/budget_pilot/episode.py", "repro/repair/generation.py",
                 "scripts/run_with_local_proxy.py", "scripts/wsl_proxy_bridge.py"):
        extra[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    return {"shared_sources_and_assets": identity, "evaluation_sources": extra}


def freeze(path):
    cases = []
    rng = random.Random(2026111702)
    for task in TASKS:
        methods = list(METHODS)
        rng.shuffle(methods)
        cases.extend({"id": task + "_s0_" + m + "_high", "task": task, "seed": 0,
              "condition": "clean", "method": m, "effort": "high", "split": "development"} for m in methods)
    plan = {"schema": "surrol-agent-evaluation-development-v2", "cases": cases,
            "selection": "all five core methods, all ten tasks, already-exposed seed0; coverage and cost development, not ranking",
            "max_episodes": 50, "previous_development_attempts": 5, "development_ceiling": 150,
            "max_requests_per_episode": 100,
            "budget_s_per_episode": 900, "outer_process_deadline_s": 960,
            "max_phase_client_requests": 5000, "reported_total_tokens_stop_after_episode": 5000000,
            "max_phase_wall_s": 7200, "local_retries": 0,
            "stop_on": ["host_error", "provider_error", "outer_process_timeout", "budget_threshold", "unknown_usage"],
            "do_not_stop_for": ["task_failure", "generated_policy_error"],
            "failed_attempts_replaced": False, "formal_test_instances_exposed": 0,
            "token_threshold_is_not_upstream_hard_cap": True, "sources": sources()}
    plan["sha256"] = hashlib.sha256(encode(plan)).hexdigest()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_new(path, plan)
    return plan


def validate(path):
    plan = json.loads(Path(path).read_bytes())
    if hashlib.sha256(encode({k: v for k, v in plan.items() if k != "sha256"})).hexdigest() != plan["sha256"]:
        raise ValueError("protocol changed")
    if plan["sources"] != sources():
        raise ValueError("implementation changed after freeze")
    if (plan["schema"] != "surrol-agent-evaluation-development-v2" or len(plan["cases"]) != 50
            or {(c["task"], c["method"], c["seed"], c["effort"]) for c in plan["cases"]}
            != {(task, method, 0, "high") for task in TASKS for method in METHODS}):
        raise ValueError("development method coverage changed")
    return plan


def receipt_accounting(episode):
    """Recover attempted-request counts even after a killed episode process."""
    records = []
    for claim in sorted((Path(episode) / "requests").glob("request_*/claim.json")):
        record = claim.with_name("record.json")
        records.append(json.loads((record if record.exists() else claim).read_bytes()))
    values = [(r.get("usage") or {}).get("total_tokens") for r in records]
    return {"client_attempts": len(records), "known_total_tokens": sum(v for v in values if v is not None),
            "unknown_usage_attempts": sum(v is None for v in values)}


def run(protocol_path, out):
    if sys.platform != "linux":
        raise ValueError("live development uses the pinned Linux/WSL environment and process-group watchdog")
    protocol_path = Path(protocol_path).absolute()
    plan = validate(protocol_path)
    relative = protocol_path.relative_to(ROOT).as_posix()
    if subprocess.check_output(["git", "show", "HEAD:" + relative], cwd=ROOT) != protocol_path.read_bytes():
        raise ValueError("commit protocol before execution")
    for name, sha in plan["sources"]["evaluation_sources"].items():
        if hashlib.sha256(subprocess.check_output(["git", "show", "HEAD:" + name], cwd=ROOT)).hexdigest() != sha:
            raise ValueError("commit exact implementation first")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT) != subprocess.check_output(
            ["git", "rev-parse", "origin/main"], cwd=ROOT):
        raise ValueError("push frozen protocol first")
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "protocol.json", plan)
    started = time.monotonic()
    rows, known_tokens, requests, unknown_attempts = [], 0, 0, 0
    for index, case in enumerate(plan["cases"]):
        if time.monotonic() - started + plan["outer_process_deadline_s"] > plan["max_phase_wall_s"]:
            break  # Leave enough phase time for the next complete episode budget.
        folder = out / case["id"]
        folder.mkdir()
        write_new(folder / "claim.json", case)
        command = [sys.executable, "-u", "-m", "repro.agent_evaluation.episode", "--protocol", str(protocol_path),
                   "--index", str(index), "--out", str(folder / "episode")]
        process = run_process(command, ROOT, folder / "process.log", plan["outer_process_deadline_s"])
        write_new(folder / "process.json", process)
        result_path = folder / "episode/result.json"
        result = json.loads(result_path.read_bytes()) if result_path.exists() else None
        receipts = receipt_accounting(folder / "episode")
        row = {"case": case, "process": process, "result": result, "receipt_accounting": receipts,
               "result_sha256": hashlib.sha256(result_path.read_bytes()).hexdigest() if result_path.exists() else None}
        rows.append(row)
        usage = (result or {}).get("accounting", {}).get("usage", {}).get("total_tokens", {})
        known_tokens += receipts["known_total_tokens"]
        requests += receipts["client_attempts"]
        unknown_attempts += receipts["unknown_usage_attempts"]
        print(json.dumps({"case": case["id"], "status": (result or {}).get("status"),
                          "success": (result or {}).get("success"), "client_requests": requests,
                          "known_tokens": known_tokens}), flush=True)
        if (process["exit_code"] != 0 or process["timed_out"] or result is None
                or unknown_attempts or usage.get("unknown_records", 1)
                or known_tokens >= plan["reported_total_tokens_stop_after_episode"]
                or requests >= plan["max_phase_client_requests"] or time.monotonic() - started >= plan["max_phase_wall_s"]):
            break
    summary = {"schema": "surrol-agent-evaluation-development-summary-v1", "protocol_sha256": plan["sha256"],
               "attempted": len(rows), "planned": len(plan["cases"]), "rows": rows, "known_total_tokens": known_tokens,
               "client_requests": requests, "unknown_usage_attempts": unknown_attempts,
               "wall_s": time.monotonic() - started,
               "formal_test_instances_exposed": 0, "phase_exhausted": len(rows) == len(plan["cases"])}
    write_new(out / "summary.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "run"))
    parser.add_argument("--protocol", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "freeze":
        print(json.dumps({"sha256": freeze(args.out)["sha256"]}))
    else:
        run(args.protocol, args.out)
