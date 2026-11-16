"""Freeze and run a four-episode AppWorld development pilot, without replacements."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from .bridge import ROOT, worker_environment
from .episode import implementation, run_episode, sha, write


def require(ok, message):
    if not ok:
        raise ValueError(message)


def worker_identity(python):
    code = """import hashlib, importlib.metadata, json, pathlib, sys
import appworld
root = pathlib.Path(appworld.__file__).parent
files = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
         for p in sorted(root.rglob('*.py'))}
packages = sorted((d.metadata['Name'].lower(), d.version) for d in importlib.metadata.distributions())
print(json.dumps({'python': sys.version, 'appworld': importlib.metadata.version('appworld'),
 'package_python_sha256': hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),
 'package_python_files': len(files),
 'dependencies_sha256': hashlib.sha256(json.dumps(packages).encode()).hexdigest()}))
"""
    output = subprocess.check_output([str(python), "-c", code], env=worker_environment(),
                                     cwd=Path(python).resolve().parent, timeout=30)
    return json.loads(output)


def select_tasks(lines):
    selected, seen = [], {"82e2fac"}  # Exclude the interface-preflight scenario.
    for line in lines:
        task = line.strip()
        if not task:
            continue
        scenario, variant = task.rsplit("_", 1)
        require(variant.isdigit() and scenario.isalnum(), "Unexpected dataset identity format")
        if scenario not in seen:
            selected.append(task)
            seen.add(scenario)
        if len(selected) == 2:
            break
    require(len(selected) == 2, "Need two distinct development scenarios")
    return selected


def data_identity(root, tasks):
    data = Path(root) / "data"
    files = [data / "version.txt", data / "datasets/train.txt"]
    for directory in [data / "base_dbs", data / "api_docs", *[data / "tasks" / task for task in tasks]]:
        files.extend(sorted(path for path in directory.rglob("*")
                            if path.is_file() and "__pycache__" not in path.parts
                            and path.suffix not in (".pyc", ".pyo")))
    return {str(path.relative_to(data)): sha(path) for path in files}


def prepare(args):
    require(not args.protocol.exists(), "Refusing to overwrite frozen protocol")
    root = args.root.resolve()
    require(not root.is_relative_to(ROOT), "Raw AppWorld data must stay outside Git")
    train = root / "data/datasets/train.txt"
    tasks = select_tasks(train.read_text().splitlines())
    cases = []
    for pair, task in enumerate(tasks):
        for order, effort in enumerate(("high", "low") if pair == 0 else ("low", "high")):
            name = f"appworld-budget-pilot-v1-20261116-p{pair}-{effort}"
            cases.append({"mode": "online", "model": "gpt-6-astra", "effort": effort,
                          "task_id": task, "split": "train", "experiment_name": name,
                          "max_model_calls": 40, "budget_s": 900, "cell_timeout_s": 30,
                          "pair": pair, "order": order})
            require(not (root / "experiments/outputs" / name).exists(), "Episode already exists")
    protocol = {
        "schema": "pyrua-appworld-budget-pilot-v1", "study_name": "appworld-budget-pilot-v1-20261116",
        "purpose": "bounded online adapter/effort development pilot, not a final benchmark or router study",
        "cases": cases, "max_episodes": 4, "max_model_requests": 160,
        "outer_episode_timeout_s": 1020, "world_root": str(root),
        "worker_python": str(args.worker_python.absolute()),
        "train_manifest_sha256": sha(train),
        "selected_data_sha256": data_identity(root, tasks),
        "controller_httpx_version": importlib.metadata.version("httpx"),
        "selection": "first task of first two train scenarios after excluding preflight scenario 82e2fac; no task instructions/difficulty used",
        "ordering": "first pair high-low, second pair low-high; sequential fresh processes",
        "implementation": implementation(), "worker_identity": worker_identity(args.worker_python),
        "policy": {"tool_choice": "required", "nudges": 0, "client_retries": 0,
                   "client_max_tokens": 8192, "upstream_output_cap_verified": False,
                   "proxy_internal_retries_known": False, "missing_optional_usage": None,
                   "evaluation_feedback_to_agent": False, "finish_required_for_protocol_completion": True,
                   "bootstrap": "public task, supervisor, app overview, api_docs and supervisor documentation",
                   "further_docs": "queried through public API inside generated Python",
                   "feedback_limit": "unchanged native ArmResult, 20000 characters",
                   "code_execution": "persistent AppWorld worker with public API and stock execution guard",
                   "failure_handling": "record all; stop study on provider/host/scoring failure; no replacement",
                   "task_selection_after_outcomes": False},
        "continuation_rules": [
            "No complex budget router or fusion is authorized by this four-episode pilot result alone.",
            "Audit raw wire records, complete online feedback, task pairing and independent scoring first.",
            "Adapter/service problems stop the run; diagnose before any new frozen segment, retain all costs.",
            "If both efforts work, consider a separate bounded wider development comparison; do not infer noninferiority.",
            "A discordant pair is diagnostic evidence, not a causal label that a particular call needed high effort.",
            "Protocol completion, supervisor declaration and external task success are distinct endpoints.",
            "Infrastructure-truncated states remain unknown for external success; include them as operational non-successes.",
        ],
    }
    require(protocol["worker_identity"]["appworld"] == "0.1.3.post1", "Unexpected AppWorld version")
    args.protocol.parent.mkdir(parents=True, exist_ok=True)
    write(args.protocol, protocol)
    print(json.dumps({"protocol_sha256": sha(args.protocol), "tasks": tasks, "episodes": len(cases)}))


def validate(args):
    require(sha(args.protocol) == args.protocol_sha256, "Protocol hash differs")
    protocol = json.loads(args.protocol.read_bytes())
    require(protocol["implementation"] == implementation(), "Implementation changed after freeze")
    require(protocol["worker_identity"] == worker_identity(protocol["worker_python"]), "Worker environment changed")
    require(protocol["controller_httpx_version"] == importlib.metadata.version("httpx"), "Controller HTTP dependency changed")
    require(protocol["selected_data_sha256"] == data_identity(protocol["world_root"],
            list(dict.fromkeys(case["task_id"] for case in protocol["cases"]))), "Frozen task data changed")
    require(sha(Path(protocol["world_root"]) / "data/datasets/train.txt") ==
            protocol["train_manifest_sha256"], "Train partition changed")
    require(len(protocol["cases"]) == protocol["max_episodes"] == 4, "Episode ceiling changed")
    require(sum(c["max_model_calls"] for c in protocol["cases"]) == protocol["max_model_requests"] == 160,
            "Request ceiling differs")
    relative = args.protocol.resolve().relative_to(ROOT).as_posix()
    committed = subprocess.check_output(["git", "show", "HEAD:" + relative], cwd=ROOT)
    require(committed == args.protocol.read_bytes(), "Protocol must be committed byte-for-byte before running")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT) ==
            subprocess.check_output(["git", "rev-parse", "refs/remotes/origin/main"], cwd=ROOT),
            "Push the frozen protocol before running")
    return protocol


def execute_case(args):
    protocol = validate(args)
    config = protocol["cases"][args.index]
    key = os.environ.get("OPENAI_API_KEY")
    endpoint = os.environ.get("OPENAI_BASE_URL")
    require(bool(key) and bool(endpoint), "Use the existing local proxy credential wrapper")
    result = run_episode(config, args.out / f"case-{args.index:02d}",
                         worker_python=protocol["worker_python"], world_root=protocol["world_root"],
                         base_url=endpoint, api_key=key)
    print(json.dumps({key: result.get(key) for key in
                      ("status", "task_success", "protocol_complete", "model_calls", "provider_failed", "infrastructure_failed")}))


def run(args):
    protocol = validate(args)
    require(not args.out.exists(), "Refusing to rerun or overwrite a claimed study")
    require(args.out.resolve().is_relative_to(Path(protocol["world_root"])), "Raw outputs must stay in isolated root")
    args.out.mkdir()
    state = {"schema": "appworld-pilot-progress-v1", "protocol_sha256": args.protocol_sha256,
             "status": "running", "completed": [], "model_requests": 0}
    write(args.out / "progress.json", state)
    for index, case in enumerate(protocol["cases"]):
        require(state["model_requests"] + case["max_model_calls"] <= protocol["max_model_requests"],
                "Insufficient aggregate request budget for another complete episode")
        print(json.dumps({"starting": index, "task": case["task_id"], "effort": case["effort"]}), flush=True)
        command = [sys.executable, "-u", "-m", "repro.appworld_online.study", "episode",
                   "--protocol", str(args.protocol), "--protocol-sha256", args.protocol_sha256,
                   "--out", str(args.out), "--index", str(index)]
        started = time.perf_counter()
        fault = None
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
        result_path = args.out / f"case-{index:02d}/result.json"
        row = {"index": index, "case": case, "outer_process_s": time.perf_counter() - started,
               "fault": fault, "result_sha256": sha(result_path) if result_path.exists() else None}
        if result_path.exists():
            result = json.loads(result_path.read_bytes())
            row.update({key: result[key] for key in ("task_success", "protocol_complete", "model_calls",
                                                    "provider_failed", "infrastructure_failed")})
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
    freeze = sub.add_parser("prepare")
    freeze.add_argument("--root", type=Path, required=True)
    freeze.add_argument("--worker-python", type=Path, required=True)
    freeze.add_argument("--protocol", type=Path, required=True)
    for name in ("run", "episode"):
        child = sub.add_parser(name)
        child.add_argument("--protocol", type=Path, required=True)
        child.add_argument("--protocol-sha256", required=True)
        child.add_argument("--out", type=Path, required=True)
        if name == "episode":
            child.add_argument("--index", type=int, required=True)
    args = parser.parse_args()
    args.protocol = args.protocol.resolve()
    if hasattr(args, "out"):
        args.out = args.out.resolve()
    {"prepare": prepare, "run": run, "episode": execute_case}[args.command](args)


if __name__ == "__main__":
    main()
