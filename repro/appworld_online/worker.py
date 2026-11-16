"""AppWorld process boundary: public execution only, or separate offline scoring.

The controller never imports AppWorld/freezegun. No evaluator is available on
the execution RPC interface. Raw task content and logs stay in an external root.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback


def write_json(path, value):
    Path(path).write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def clock():
    return time.clock_gettime(time.CLOCK_MONOTONIC)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--experiment", required=True)
    parser.add_argument("--split", choices=("train", "dev"), default="train")
    parser.add_argument("--phase", choices=("execute", "score"), default="execute")
    parser.add_argument("--cell-timeout", type=int, default=30)
    parser.add_argument("--score-output", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    repo = Path(__file__).resolve().parents[2]
    if root.is_relative_to(repo) or repo.is_relative_to(root):
        raise ValueError("AppWorld root must be outside the repository")
    if not args.experiment or Path(args.experiment).name != args.experiment:
        raise ValueError("experiment must be a simple name")
    os.environ["APPWORLD_ROOT"] = str(root)
    os.environ["APPWORLD_CACHE"] = str(root / "cache")
    os.chdir(root)
    with contextlib.redirect_stdout(sys.stderr):
        from appworld import AppWorld, load_task_ids
        if args.task_id not in load_task_ids(args.split):
            raise ValueError("Task is not in the declared development split")
    if args.phase == "score":
        if args.score_output is None:
            raise ValueError("score output required")
        with contextlib.redirect_stdout(sys.stderr):
            from appworld.evaluator import evaluate_task
            result = evaluate_task(args.task_id, args.experiment, save_report=True)
        write_json(args.score_output, {
            "success": result.success, "pass_count": result.pass_count,
            "fail_count": result.fail_count, "num_tests": result.num_tests,
        })
        return
    destination = root / "experiments/outputs" / args.experiment
    if destination.exists():
        raise ValueError("Refusing to replace an existing task world")
    world = None
    try:
        with contextlib.redirect_stdout(sys.stderr):
            world = AppWorld(
                task_id=args.task_id, experiment_name=args.experiment,
                load_ground_truth=False, random_seed=100,
                max_interactions=1000, max_api_calls_per_interaction=1000,
                timeout_seconds=args.cell_timeout,
            )
        if world.task.ground_truth is not None:
            raise RuntimeError("Execution world loaded ground truth")
        context = {
            "instruction": world.task.instruction,
            "supervisor": world.task.supervisor,
            "app_descriptions": world.task.app_descriptions,
            "bootstrap_api_docs": {
                name: world.task.api_docs[name] for name in ("api_docs", "supervisor")
            },
        }
        data = root / "data"
        inputs = [data / "version.txt", data / "tasks" / args.task_id / "specs.json"]
        for folder in (data / "base_dbs", data / "tasks" / args.task_id / "dbs", data / "api_docs"):
            inputs.extend(sorted(path for path in folder.rglob("*") if path.is_file()))
        input_hashes = {str(path.relative_to(data)): hashlib.sha256(path.read_bytes()).hexdigest()
                        for path in inputs}
        print(json.dumps({"id": 0, "ok": True, "context": context,
                          "initial_input_sha256": input_hashes,
                          "ground_truth_loaded": False,
                          "task_declared_complete": world.task_completed()}), flush=True)
        for line in sys.stdin:
            request = json.loads(line)
            if set(request) != {"id", "command", "code"}:
                raise ValueError("Invalid RPC fields")
            response = {"id": request["id"], "ok": True}
            if request["command"] == "close":
                with contextlib.redirect_stdout(sys.stderr):
                    world.close()
                world = None
                print(json.dumps(response), flush=True)
                break
            if request["command"] != "execute" or not isinstance(request["code"], str):
                raise ValueError("Only code execution and close are supported")
            started = clock()
            with contextlib.redirect_stdout(sys.stderr):
                output = world.execute(request["code"])
                terminal = world.task_completed()
            response.update(output=output, task_declared_complete=terminal,
                            execution_s=clock() - started)
            print(json.dumps(response, ensure_ascii=False), flush=True)
    finally:
        if world is not None:
            with contextlib.redirect_stdout(sys.stderr):
                world.close()


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        traceback.print_exc(file=sys.stderr)
        raise SystemExit(2)
