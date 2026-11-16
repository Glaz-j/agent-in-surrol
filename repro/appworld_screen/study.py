"""Six dev scenarios, balanced high/low order, no task or attempt replacement."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import random
import signal
import subprocess
import sys
import time

from repro.appworld_online.bridge import ROOT
from repro.appworld_online.episode import implementation, run_episode, sha, write
from repro.appworld_online.study import data_identity, require, worker_identity

NAME = "appworld-budget-dev-screen-v1-20261116"
SEED = 20261116
SCENARIOS = 6
PILOT = ROOT / "results/appworld-budget-pilot-v1-20261116"


def select_tasks(lines):
    groups = {}
    for line in lines:
        task = line.strip()
        if not task:
            continue
        scenario, variant = task.rsplit("_", 1)
        require(variant.isdigit() and scenario.isalnum(), "Unexpected dataset identity format")
        groups.setdefault(scenario, []).append(task)
    require(len(groups) >= SCENARIOS, "Insufficient development scenarios")
    selected = random.Random(SEED).sample(list(groups), SCENARIOS)
    return [groups[scenario][0] for scenario in selected]


def cases_for(tasks):
    require(len(tasks) == SCENARIOS and len({task.rsplit('_', 1)[0] for task in tasks}) == SCENARIOS,
            "Need six distinct scenarios")
    cases = []
    for pair, task in enumerate(tasks):
        for order, effort in enumerate(("high", "low") if pair % 2 == 0 else ("low", "high")):
            cases.append({"mode": "online", "model": "gpt-6-astra", "effort": effort,
                          "task_id": task, "split": "dev", "experiment_name": f"{NAME}-p{pair}-{effort}",
                          "max_model_calls": 40, "budget_s": 900, "cell_timeout_s": 30,
                          "pair": pair, "order": order})
    return cases


def prepare(args):
    require(not args.protocol.exists(), "Refusing to overwrite a protocol")
    root = args.root.resolve()
    require(not root.is_relative_to(ROOT), "Raw AppWorld data must stay outside Git")
    dev = root / "data/datasets/dev.txt"
    tasks = select_tasks(dev.read_text().splitlines())
    cases = cases_for(tasks)
    pilot = json.loads((PILOT / "protocol.json").read_bytes())
    pilot_audit = json.loads((PILOT / "audit.json").read_bytes())
    require(pilot_audit["complete"] and pilot_audit["passed"] and pilot_audit["episodes"] == 4,
            "Audited online pilot is required")
    require(implementation() == pilot["implementation"], "Online adapter changed since pilot")
    require(worker_identity(args.worker_python) == pilot["worker_identity"], "AppWorld environment changed")
    for case in cases:
        require(not (root / "experiments/outputs" / case["experiment_name"]).exists(), "Episode already exists")
    protocol = {
        "schema": "pyrua-appworld-budget-dev-screen-v1", "study_name": NAME,
        "purpose": "bounded development screen for effort demand and cache-aware cost, not final testing",
        "cases": cases, "max_episodes": 12, "max_model_requests": 480,
        "outer_episode_timeout_s": 1020, "world_root": str(root),
        "worker_python": str(args.worker_python.absolute()),
        "dev_manifest_sha256": sha(dev), "selected_data_sha256": data_identity(root, tasks),
        "controller_httpx_version": importlib.metadata.version("httpx"),
        "selection_seed": SEED, "selection": "random.sample over dev scenario IDs in official manifest order; first listed variant per chosen scenario; no difficulty/instruction/outcome filtering",
        "ordering": "alternate high-low and low-high across six pairs; exactly three pairs per order",
        "pilot_protocol_sha256": sha(PILOT / "protocol.json"), "pilot_audit_sha256": sha(PILOT / "audit.json"),
        "implementation": pilot["implementation"], "worker_identity": pilot["worker_identity"],
        "dispatcher_sha256": sha(Path(__file__)), "policy": pilot["policy"],
        "continuation_rules": [
            "Report all 12 attempts, paired quality discordances, and all three billing buckets; do not infer dollar cost without prices.",
            "Stop on provider, host, scoring or outer-watchdog faults. Preserve all requests and do not replace scenes or retry episodes.",
            "Zero new low failures plus nonincreasing uncached input/cached input/output is only a development efficiency signal, not noninferiority.",
            "Mixed cost buckets without quality loss do not justify an adaptive router; inspect cache and generation evidence first.",
            "Low-only failures require mechanism analysis. One discordant pair does not identify an effort-caused failure or per-call training label.",
            "Failures shared by both efforts first require checking whether the issue is reasoning, information, code execution or an adapter defect.",
            "No prompt optimization, learned budget controller, memory, GEPA fusion or task-specific repair is added during this screen.",
            "Remaining dev scenarios and other variants are not automatically evaluated; any expansion gets a separate protocol and budget.",
        ],
    }
    args.protocol.parent.mkdir(parents=True, exist_ok=True)
    write(args.protocol, protocol)
    print(json.dumps({"protocol_sha256": sha(args.protocol), "tasks": tasks, "episodes": len(cases)}))


def validate(args):
    require(sha(args.protocol) == args.protocol_sha256, "Protocol hash differs")
    protocol = json.loads(args.protocol.read_bytes())
    require(protocol["dispatcher_sha256"] == sha(Path(__file__)), "Dispatcher changed")
    require(protocol["implementation"] == implementation(), "Online adapter changed")
    require(protocol["worker_identity"] == worker_identity(protocol["worker_python"]), "Worker environment changed")
    require(protocol["controller_httpx_version"] == importlib.metadata.version("httpx"), "HTTP dependency changed")
    root = Path(protocol["world_root"])
    dev = root / "data/datasets/dev.txt"
    require(sha(dev) == protocol["dev_manifest_sha256"], "Development partition changed")
    tasks = select_tasks(dev.read_text().splitlines())
    require(protocol["cases"] == cases_for(tasks), "Selection or budget changed")
    require(protocol["selected_data_sha256"] == data_identity(root, tasks), "Frozen data changed")
    require(len(protocol["cases"]) == protocol["max_episodes"] == 12 and
            sum(case["max_model_calls"] for case in protocol["cases"]) == protocol["max_model_requests"] == 480,
            "Aggregate limit changed")
    relative = args.protocol.resolve().relative_to(ROOT).as_posix()
    require(subprocess.check_output(["git", "show", "HEAD:" + relative], cwd=ROOT) == args.protocol.read_bytes(),
            "Commit protocol before running")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT) ==
            subprocess.check_output(["git", "rev-parse", "refs/remotes/origin/main"], cwd=ROOT),
            "Push protocol before running")
    return protocol


def execute_case(args):
    protocol = validate(args)
    require(0 <= args.index < len(protocol["cases"]), "Invalid case index")
    key, endpoint = os.environ.get("OPENAI_API_KEY"), os.environ.get("OPENAI_BASE_URL")
    require(bool(key) and bool(endpoint), "Use the existing local credential wrapper")
    result = run_episode(protocol["cases"][args.index], args.out / f"case-{args.index:02d}",
                         worker_python=protocol["worker_python"], world_root=protocol["world_root"],
                         base_url=endpoint, api_key=key)
    print(json.dumps({name: result.get(name) for name in
                      ("status", "task_success", "protocol_complete", "model_calls", "provider_failed", "infrastructure_failed")}))


def run(args):
    protocol = validate(args)
    require(not args.out.exists(), "Refusing to rerun or overwrite a claimed study")
    require(args.out.resolve().is_relative_to(Path(protocol["world_root"])), "Raw output must stay in isolated root")
    args.out.mkdir()
    state = {"schema": "appworld-dev-screen-progress-v1", "protocol_sha256": args.protocol_sha256,
             "status": "running", "completed": [], "model_requests": 0}
    write(args.out / "progress.json", state)
    for index, case in enumerate(protocol["cases"]):
        require(state["model_requests"] + case["max_model_calls"] <= protocol["max_model_requests"], "Request budget insufficient")
        print(json.dumps({"starting": index, "task": case["task_id"], "effort": case["effort"]}), flush=True)
        command = [sys.executable, "-u", "-m", "repro.appworld_screen.study", "episode",
                   "--protocol", str(args.protocol), "--protocol-sha256", args.protocol_sha256,
                   "--out", str(args.out), "--index", str(index)]
        started, fault = time.perf_counter(), None
        with (args.out / f"case-{index:02d}.log").open("wb") as log:
            try:
                child = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=log, start_new_session=True)
                code = child.wait(timeout=protocol["outer_episode_timeout_s"])
                if code:
                    fault = "child_exit_" + str(code)
            except subprocess.TimeoutExpired:
                fault = "outer_timeout"
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait(timeout=5)
        path = args.out / f"case-{index:02d}/result.json"
        row = {"index": index, "case": case, "outer_process_s": time.perf_counter() - started,
               "fault": fault, "result_sha256": sha(path) if path.exists() else None}
        if path.exists():
            result = json.loads(path.read_bytes())
            row.update({key: result[key] for key in ("task_success", "protocol_complete", "model_calls", "provider_failed", "infrastructure_failed")})
            state["model_requests"] += result["model_calls"]
            if result["provider_failed"] or result["infrastructure_failed"]:
                row["fault"] = row["fault"] or "provider_or_host_or_scoring_failure"
        else:
            row["fault"] = row["fault"] or "missing_episode_result"
        state["completed"].append(row)
        if row["fault"]:
            state["status"] = "stopped_on_fault"
        write(args.out / "progress.json", state)
        print(json.dumps(row), flush=True)
        if row["fault"]:
            break
    else:
        state["status"] = "finished_pending_audit"
        write(args.out / "progress.json", state)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--root", type=Path, required=True)
    prepare_parser.add_argument("--worker-python", type=Path, required=True)
    prepare_parser.add_argument("--protocol", type=Path, required=True)
    for command in ("run", "episode"):
        child = sub.add_parser(command)
        child.add_argument("--protocol", type=Path, required=True)
        child.add_argument("--protocol-sha256", required=True)
        child.add_argument("--out", type=Path, required=True)
        if command == "episode":
            child.add_argument("--index", type=int, required=True)
    args = parser.parse_args()
    args.protocol = args.protocol.resolve()
    if hasattr(args, "out"):
        args.out = args.out.resolve()
    {"prepare": prepare, "run": run, "episode": execute_case}[args.command](args)


if __name__ == "__main__":
    main()
