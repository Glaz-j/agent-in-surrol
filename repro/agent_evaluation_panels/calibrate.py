"""Sixty reference-controller executions for B2 feasibility; no model calls."""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from repro.paired.suite import TASKS, source_identity
from repro.paired.process_watchdog import run_process
from repro.agent_evaluation.transport import encode, write_new
from .attenuation import specification

ROOT = Path(__file__).resolve().parents[2]


def sources():
    extra = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(Path(__file__).parent.glob("*.py"))}
    for name in ("repro/deployment/measurement.py", "repro/deployment/program.py",
                 "repro/efficiency/scenarios.py", "repro/stress/scenarios.py",
                 "repro/agent_evaluation/transport.py"):
        extra[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    return {"shared": source_identity(ROOT), "calibration": extra}


def freeze(path):
    cases = [{"task": task, "seed": seed, "gain": gain,
              "id": f"{task}_s{seed}_gain{str(gain).replace('.', 'p')}"}
             for task in TASKS for seed in (0, 1) for gain in (1.0, .75, .5)]
    plan = {"schema": "evaluation-attenuation-calibration-v1", "cases": cases,
            "max_executions": 60, "model_requests": 0, "outer_timeout_s": 120,
            "controller": "official environment get_oracle_action on current raw observation, clipped to [-1,1]",
            "conditions": {task: [specification(task, gain) for gain in (1.0, .75, .5)] for task in TASKS},
            "selection": "prefer gain .5, otherwise .75; every task needs at least one seed successful both clean and perturbed; at most two additional failures over clean across 20 cases; every task must have a changed action",
            "failure_fallback": "if neither global gain qualifies, report incomplete calibration; no test-score-based tuning or unregistered extra executions",
            "sources": sources()}
    plan["sha256"] = hashlib.sha256(encode(plan)).hexdigest()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_new(path, plan)
    return plan


def validate(path):
    plan = json.loads(Path(path).read_bytes())
    if hashlib.sha256(encode({k: v for k, v in plan.items() if k != "sha256"})).hexdigest() != plan["sha256"]:
        raise ValueError("calibration protocol changed")
    if plan["sources"] != sources():
        raise ValueError("calibration implementation changed")
    return plan


def episode(case, out):
    import numpy as np
    import repro.code_as_action
    from pyrualean.hosts import surrol_native as host
    from repro.paired.scene import pinned_rng, capture_initial_state
    from .attenuation import Recorder
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "attempt.json", case)
    backend = recorder = None
    result = {"case": case, "model_requests": 0, "status": "host_error", "success": None}
    try:
        cell = host.Cell(case["task"], seed=case["seed"]).with_budget()
        with pinned_rng(case["seed"]) if case["task"] == "ActiveTrack" else contextlib.nullcontext():
            backend, _ = host.boot(cell, out)
        card = host.dump_card(backend, cell, out)
        result.update(capture_initial_state(backend, task=case["task"], seed=case["seed"],
            trajectory_seed=case["seed"], images=card.images, out_dir=out / "host_diagnostics"))
        recorder = Recorder(backend, case["gain"])
        for _ in range(500 if case["task"] == "ActiveTrack" else 50):
            raw = backend._inner._get_obs()
            action = np.clip(np.asarray(backend._inner.get_oracle_action(raw), dtype=np.float64), -1.0, 1.0)
            backend._step(action)
            if backend.solved() or backend._truncated or getattr(backend, "_lost", False):
                break
        result.update(status="completed", success=bool(backend.solved()), env_steps=backend.env_steps(),
                      **recorder.metrics())
        write_new(out / "actions.json", recorder.actions)
        write_new(out / "final_state.json", recorder.states())
    except Exception as exc:
        result["error_type"] = type(exc).__name__
    finally:
        if backend is not None:
            with contextlib.suppress(Exception):
                backend.close()
        result["evidence_sha256"] = {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file()}
        write_new(out / "result.json", result)
    return result


def select(rows):
    indexed = {(r["case"]["task"], r["case"]["seed"], r["case"]["gain"]): r for r in rows}
    expected = {(task, seed, gain) for task in TASKS for seed in (0, 1) for gain in (1.0, .75, .5)}
    if len(rows) != 60 or set(indexed) != expected or any(r["status"] != "completed" for r in rows):
        return {"selected_gain": None, "reason": "incomplete calibration"}
    clean_successes = sum(indexed[task, seed, 1.0]["success"] for task in TASKS for seed in (0, 1))
    decisions = []
    for gain in (.5, .75):
        paired_tasks = [task for task in TASKS if any(indexed[task, seed, 1.0]["success"] and
                         indexed[task, seed, gain]["success"] for seed in (0, 1))]
        exposed_tasks = [task for task in TASKS if any(indexed[task, seed, gain]["changed_command_steps"] > 0 for seed in (0, 1))]
        successes = sum(indexed[task, seed, gain]["success"] for task in TASKS for seed in (0, 1))
        qualifies = len(paired_tasks) == len(exposed_tasks) == 10 and successes >= clean_successes - 2
        decisions.append({"gain": gain, "paired_feasible_tasks": paired_tasks, "exposed_tasks": exposed_tasks,
                          "successes": successes, "qualifies": qualifies})
    return {"selected_gain": next((d["gain"] for d in decisions if d["qualifies"]), None),
            "clean_successes": clean_successes, "decisions": decisions,
            "general_solvability_guarantee": False, "reference_only_not_agent_ranking": True}


def run(protocol, out):
    protocol = Path(protocol).absolute()
    plan = validate(protocol)
    for name in [protocol.relative_to(ROOT).as_posix(), *plan["sources"]["calibration"]]:
        if subprocess.check_output(["git", "show", "HEAD:" + name], cwd=ROOT) != (ROOT / name).read_bytes():
            raise ValueError("commit exact calibration inputs before running")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT) != subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT):
        raise ValueError("push calibration before running")
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "protocol.json", plan)
    rows = []
    for index, case in enumerate(plan["cases"]):
        folder = out / case["id"]
        folder.mkdir()
        process = run_process([sys.executable, "-u", "-m", "repro.agent_evaluation_panels.calibrate", "worker",
            "--protocol", str(protocol), "--index", str(index), "--out", str(folder / "episode")],
            ROOT, folder / "process.log", plan["outer_timeout_s"])
        write_new(folder / "process.json", process)
        path = folder / "episode/result.json"
        result = json.loads(path.read_bytes()) if path.exists() else {"case": case, "status": "process_error"}
        rows.append(result)
        print(json.dumps({"case": case["id"], "status": result["status"], "success": result.get("success")}), flush=True)
        if process["exit_code"] != 0 or result["status"] != "completed":
            break
    write_new(out / "summary.json", {"protocol_sha256": plan["sha256"], "rows": rows, "attempts": len(rows), "selection": select(rows)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "run", "worker"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--protocol", type=Path)
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    if args.mode == "freeze":
        print(json.dumps({"sha256": freeze(args.out)["sha256"]}))
    elif args.mode == "run":
        run(args.protocol, args.out)
    else:
        plan = validate(args.protocol)
        if not 0 <= args.index < len(plan["cases"]):
            raise ValueError("unregistered calibration case")
        result = episode(plan["cases"][args.index], args.out)
        raise SystemExit(0 if result["status"] == "completed" else 2)
