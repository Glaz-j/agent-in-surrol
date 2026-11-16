"""No-model AppWorld interface checks; keep fixtures and raw evidence outside Git.

Run in a dedicated AppWorld environment. Fixture code and task-derived outputs
must be shared through AppWorld's encrypted bundle utilities, not as plaintext.
Scoring starts in a separate process only after both execution worlds close.
This is an interface test, not a PyRUA agent or a benchmark success measurement.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clock():
    # AppWorld/freezegun patches perf_counter and monotonic while a world is open.
    # Linux clock_gettime stays tied to the host clock, not the simulated date.
    return time.clock_gettime(time.CLOCK_MONOTONIC)


def write_json(path, value):
    Path(path).write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def check_step(record, expected):
    output = record["output"]
    checks = []
    if "equals" in expected:
        checks.append(output.strip() == expected["equals"])
    if "contains" in expected:
        checks.append(all(fragment in output for fragment in expected["contains"]))
    if "terminal" in expected:
        checks.append(record["terminal"] == expected["terminal"])
    require(bool(checks), "Every fixture step needs a concrete expectation")
    return all(checks)


def execute_worlds(args):
    from appworld import AppWorld, load_task_ids

    fixture = json.loads(args.fixture.read_bytes())
    task_id = load_task_ids("train")[0]  # No difficulty or success filtering.
    evidence = args.evidence
    require(not evidence.exists(), "Refusing to overwrite a previous preflight")
    for world_spec in fixture["worlds"]:
        folder = args.root / "experiments/outputs" / world_spec["experiment_name"]
        require(not folder.exists(), "Refusing to overwrite an AppWorld experiment")
    evidence.mkdir(parents=True)
    write_json(evidence / "fixture.json", fixture)
    results = []
    for world_spec in fixture["worlds"]:
        started = clock()
        with AppWorld(
            task_id=task_id,
            experiment_name=world_spec["experiment_name"],
            load_ground_truth=False,
            max_interactions=40,
            max_api_calls_per_interaction=1000,
            random_seed=100,
            timeout_seconds=30,
        ) as world:
            require(world.task.ground_truth is None, "Execution world loaded ground truth")
            require(not world.task_completed(), "New world is already terminal")
            loaded_at = clock()
            clock_probe_start = clock()
            time.sleep(0.03)
            clock_probe_seconds = clock() - clock_probe_start
            require(0.02 <= clock_probe_seconds < 10, "Host clock does not advance normally")
            public_context = {
                "instruction": world.task.instruction,
                "supervisor": world.task.supervisor,
                "app_descriptions": world.task.app_descriptions,
                "api_docs": world.task.api_docs,
            }
            context_path = evidence / (world_spec["name"] + "-context.json")
            write_json(context_path, public_context)
            row = {
                "name": world_spec["name"],
                "experiment_name": world_spec["experiment_name"],
                "task_id": task_id,
                "ground_truth_loaded": False,
                "public_context_keys": list(public_context),
                "public_context_sha256": digest(context_path),
                "load_seconds": loaded_at - started,
                "host_clock_probe_seconds": clock_probe_seconds,
                "steps": [],
            }
            journal_path = evidence / (world_spec["name"] + "-journal.json")
            for step in world_spec["steps"]:
                before = clock()
                output = world.execute(step["code"])
                record = {
                    "name": step["name"],
                    "code": step["code"],
                    "output": output,
                    "seconds": clock() - before,
                    "terminal": world.task_completed(),
                    "expected": step["expected"],
                }
                record["passed"] = check_step(record, step["expected"])
                row["steps"].append(record)
                write_json(journal_path, row)
                require(record["passed"], "Interface check failed: " + step["name"])
            row["execution_finished_before_scoring"] = True
        write_json(journal_path, row)
        results.append(row)
    write_json(evidence / "execution.json", results)


def score(args):
    from appworld.evaluator import evaluate_task

    execution = json.loads((args.evidence / "execution.json").read_bytes())
    rows = []
    for row in execution:
        tracker = evaluate_task(
            task_id=row["task_id"], experiment_name=row["experiment_name"], save_report=True
        )
        # Deliberately exclude test descriptions, difficulty and answers here.
        rows.append({
            "name": row["name"],
            "task_success": tracker.success,
            "pass_count": tracker.pass_count,
            "fail_count": tracker.fail_count,
            "num_tests": tracker.num_tests,
        })
    write_json(args.evidence / "external-scores.json", rows)


def summarize(args):
    execution = json.loads((args.evidence / "execution.json").read_bytes())
    scores = json.loads((args.evidence / "external-scores.json").read_bytes())
    fixture = json.loads(args.fixture.read_bytes())
    require(len(execution) == len(fixture["worlds"]) == len(scores), "Missing worlds or scores")
    checks = []
    for row, spec, scored in zip(execution, fixture["worlds"], scores):
        require(row["name"] == spec["name"] == scored["name"], "World identity mismatch")
        require(len(row["steps"]) == len(spec["steps"]), "Missing execution steps")
        require(0.02 <= row["host_clock_probe_seconds"] < 10, "Invalid host clock probe")
        require(0 < row["load_seconds"] < 600, "Invalid world load timing")
        for actual, planned in zip(row["steps"], spec["steps"]):
            require(actual["code"] == planned["code"] and actual["name"] == planned["name"],
                    "Executed code differs from fixture")
            passed = check_step(actual, planned["expected"])
            require(passed and actual["passed"], "Execution expectation failed")
            require(0 <= actual["seconds"] < 60, "Invalid execution timing")
            checks.append({"world": row["name"], "name": actual["name"], "passed": passed})
        require(scored["task_success"] == spec["expected_external_success"],
                "Unexpected external evaluator result")
        require(scored["num_tests"] > 0 and scored["fail_count"] > 0,
                "Need an actual external negative control, not empty scoring")
    require(execution[0]["public_context_sha256"] == execution[1]["public_context_sha256"],
            "Fresh worlds have different public context")
    packages = sorted(
        (dist.metadata["Name"].lower(), dist.version)
        for dist in importlib.metadata.distributions()
    )
    lock = "\n".join(f"{name}=={version}" for name, version in packages) + "\n"
    (args.evidence / "requirements.lock.txt").write_bytes(lock.encode())
    # Bind selected train input and shared world data only; do not read test tasks.
    task_id = execution[0]["task_id"]
    data = args.root / "data"
    selected = [data / "version.txt", data / "datasets/train.txt"]
    for folder in [data / "base_dbs", data / "api_docs", data / "tasks" / task_id]:
        selected.extend(sorted(path for path in folder.rglob("*") if path.is_file()))
    manifest = {str(path.relative_to(data)): digest(path) for path in selected}
    write_json(args.evidence / "selected-input-sha256.json", manifest)
    summary = {
        "schema": "appworld-no-model-interface-preflight-v1",
        "passed": True,
        "model_calls": 0,
        "scope": "train-first-task interface checks, not agent evaluation",
        "python": platform.python_version(),
        "appworld": importlib.metadata.version("appworld"),
        "task_id": task_id,
        "fixture_sha256": digest(args.fixture),
        "source_sha256": digest(__file__),
        "requirements_sha256": digest(args.evidence / "requirements.lock.txt"),
        "input_manifest_sha256": digest(args.evidence / "selected-input-sha256.json"),
        "selected_input_files": len(manifest),
        "checks": checks,
        "execution_ground_truth_loaded": False,
        "score_process_after_execution": True,
        "timing_clock": "Linux clock_gettime(CLOCK_MONOTONIC), verified during frozen world",
        "timing_probes_seconds": [row["host_clock_probe_seconds"] for row in execution],
        "external_success": {row["name"]: row["task_success"] for row in scores},
        "same_initial_public_context": True,
        "private_evidence_sha256": {
            path.name: digest(path) for path in sorted(args.evidence.iterdir()) if path.is_file()
        },
    }
    write_json(args.evidence / "summary.json", summary)
    print(json.dumps({"passed": True, "checks": len(checks), "model_calls": 0,
                      "external_success": summary["external_success"]}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--phase", choices=("all", "execute", "score", "summarize"), default="all")
    args = parser.parse_args()
    for field in ("root", "fixture", "evidence"):
        setattr(args, field, getattr(args, field).resolve())
    require(args.evidence.is_relative_to(args.root), "Evidence must stay in the isolated root")
    repo = Path(__file__).resolve().parents[1]
    require(not args.root.is_relative_to(repo) and not repo.is_relative_to(args.root),
            "AppWorld data must stay outside this repository")
    os.environ["APPWORLD_ROOT"] = str(args.root)
    os.environ["APPWORLD_CACHE"] = str(args.root / "cache")
    os.chdir(args.root)
    if args.phase == "all":
        for phase in ("execute", "score", "summarize"):
            subprocess.run([
                sys.executable, str(Path(__file__).resolve()), "--root", str(args.root),
                "--fixture", str(args.fixture), "--evidence", str(args.evidence), "--phase", phase,
            ], check=True)
    else:
        {"execute": execute_worlds, "score": score, "summarize": summarize}[args.phase](args)


if __name__ == "__main__":
    main()
