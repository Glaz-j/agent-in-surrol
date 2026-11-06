"""Immutable development-only replay campaign; default invocation only plans."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from typing import Callable

from repro.paired.suite import (CampaignError, TASKS, _hash, _now, _read, _write_new,
                               _write_summary, parse_seeds, suite_lock)

SCHEMA = "pyrua-surrol-offline-suite-v1"
RESULT_SCHEMA = "pyrua-surrol-offline-episode-v1"
VALID_STATUSES = frozenset({"completed", "timeout", "malformed"})


def make_plan(tasks: list[str], seeds: list[int], config: dict) -> list[dict]:
    if not tasks or len(set(tasks)) != len(tasks) or any(task not in TASKS for task in tasks):
        raise ValueError("tasks must be a nonempty unique subset of the ten frozen tasks")
    if not seeds or len(set(seeds)) != len(seeds) or any(type(seed) is not int or not 0 <= seed < 40 for seed in seeds):
        raise ValueError("only distinct development seeds 0-39 are allowed")
    return [{"cell_id": f"{task}_s{seed}", "task": task, "seed": seed,
             "source_cell_id": f"{task}_s0_cells",
             "development_stratum": "seen_source_seed" if seed == 0 else "other_development_seed",
             "max_episode_steps": 500 if task == "ActiveTrack" else 50,
             "offline_budget_s": config["offline_budget_s"],
             "outer_timeout_s": config["offline_budget_s"] + config["outer_grace_s"]}
            for task in tasks for seed in seeds]


def prepare_manifest(out: Path, config: dict, plan: list[dict], bundle: dict,
                     bundle_bytes: bytes, implementation: dict, *, resume: bool) -> dict:
    identity = {"config": config, "planned_cells": plan, "bundle_sha256": bundle["bundle_sha256"],
                "bundle_file_sha256": hashlib.sha256(bundle_bytes).hexdigest(), "implementation": implementation}
    path = out / "manifest.json"
    if path.exists():
        if not resume:
            raise CampaignError("manifest already exists; use --resume for the frozen campaign")
        old = _read(path)
        if old.get("schema") != SCHEMA or old.get("identity_sha256") != _hash(old.get("identity")):
            raise CampaignError("manifest identity is invalid")
        if old["identity"] != identity:
            raise CampaignError("resume refused: bundle, plan, configuration, source or environment changed")
        if hashlib.sha256((out / "source_bundle.json").read_bytes()).hexdigest() != identity["bundle_file_sha256"]:
            raise CampaignError("frozen bundle copy changed")
        return old
    if out.exists() and any(path.name != ".suite.lock" for path in out.iterdir()):
        raise CampaignError("output is nonempty without a valid manifest")
    out.mkdir(parents=True, exist_ok=True)
    with (out / "source_bundle.json").open("xb") as handle:
        handle.write(bundle_bytes)
    manifest = {"schema": SCHEMA, "created_at": _now(), "identity": identity,
                "identity_sha256": _hash(identity)}
    _write_new(path, manifest)
    return manifest


def _cell_record(out: Path, cell: dict, manifest: dict, bundle: dict) -> dict:
    folder = out / cell["cell_id"]
    row = {**cell, "state": "planned", "terminal": False, "valid_result": False,
           "native_status": None, "environment_success": None, "recorded_dispatches": None,
           "error": None, "result": None}
    if not folder.exists() or not any(folder.iterdir()):
        return row
    try:
        execution = _read(folder / "execution.json")
        if execution.get("cell_id") != cell["cell_id"] \
                or execution.get("manifest_sha256") != manifest["identity_sha256"] \
                or execution.get("bundle_sha256") != manifest["identity"]["bundle_sha256"] \
                or type(execution.get("exit_code")) is not int or type(execution.get("timed_out")) is not bool:
            raise ValueError("terminal execution identity is invalid")
    except (OSError, ValueError, TypeError) as exc:
        row.update(state="unknown_process", error=str(exc))
        return row
    row["terminal"] = True
    if execution["timed_out"]:
        row.update(state="timeout", error="outer process deadline; no complete verdict inferred")
        return row
    if execution["exit_code"] != 0:
        row.update(state="infrastructure_failure", error=f"episode exit code {execution['exit_code']}")
        return row
    try:
        result = _read(folder / "result.json")
        if result.get("schema") != RESULT_SCHEMA:
            raise ValueError("unsupported result schema")
        for key, expected in {"task": cell["task"], "seed": cell["seed"],
                              "bundle_sha256": manifest["identity"]["bundle_sha256"],
                              "source_cell_id": cell["source_cell_id"], "split": "development",
                              "development_stratum": cell["development_stratum"],
                              "max_episode_steps": cell["max_episode_steps"],
                              "offline_budget_s": cell["offline_budget_s"]}.items():
            if result.get(key) != expected:
                raise ValueError(f"result differs from frozen plan: {key}")
        if type(result.get("environment_success")) is not bool:
            raise ValueError("no boolean environment verdict")
        for key in ("evaluation_model_calls", "evaluation_tokens", "network_requests"):
            if type(result.get(key)) is not int or result[key] != 0:
                raise ValueError(f"offline result must explicitly declare zero {key}")
        policy = bundle["policies"][cell["task"]]
        available, consumed = result.get("recorded_responses_available"), result.get("recorded_responses_consumed")
        if type(available) is not int or available != len(policy["responses"]) \
                or type(consumed) is not int or not 0 <= consumed <= available:
            raise ValueError("recorded response accounting differs from frozen policy")
        if result.get("response_sequence_sha256") != policy["response_sequence_sha256"]:
            raise ValueError("recorded policy sequence identity differs")
        status = result.get("status")
        generation = result.get("native_dispatch") or {}
        if status not in VALID_STATUSES or generation.get("status") != status:
            raise ValueError("unrecognized or inconsistent native terminal status")
        if generation.get("requests") != consumed:
            raise ValueError("native dispatches differ from in-memory response consumption")
        if result.get("error"):
            raise ValueError(f"episode error: {result['error']}")
        for field in ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256"):
            value = result.get(field)
            if field == "trajectory_sha256" and cell["task"] != "ActiveTrack" and value is None:
                continue
            if not isinstance(value, str) or len(value) != 64:
                raise ValueError(f"missing initial-state evidence: {field}")
        if not isinstance(result.get("initial_images"), list):
            raise ValueError("missing initial image evidence")
        if cell["task"] == "ActiveTrack" and result.get("trajectory_seed") != cell["seed"]:
            raise ValueError("ActiveTrack trajectory seed differs from development seed")
        if cell["seed"] == 0:
            for field in ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images"):
                if result.get(field) != policy["source_pair_evidence"].get(field):
                    raise ValueError(f"seed-0 initial state differs from source: {field}")
        if type(result.get("env_steps")) is not int or not 0 <= result["env_steps"] <= cell["max_episode_steps"]:
            raise ValueError("invalid simulator step count")
        if cell["task"] == "ActiveTrack" and result["environment_success"] and result["env_steps"] != 500:
            raise ValueError("ActiveTrack success requires all 500 simulator steps")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        row.update(state="infrastructure_failure", error=str(exc))
        return row
    row.update(result=result, valid_result=True, native_status=status,
               environment_success=result["environment_success"], recorded_dispatches=consumed,
               state="timeout" if status == "timeout" else "success" if result["environment_success"] else "policy_failure")
    return row


def summarize(out: Path, manifest: dict, bundle: dict) -> dict:
    rows = [_cell_record(out, cell, manifest, bundle) for cell in manifest["identity"]["planned_cells"]]
    counts = {state: sum(row["state"] == state for row in rows) for state in
              ("planned", "unknown_process", "success", "policy_failure", "timeout", "infrastructure_failure")}
    terminal, valid = sum(row["terminal"] for row in rows), sum(row["valid_result"] for row in rows)
    success = sum(row["valid_result"] and row["environment_success"] for row in rows)
    complete, qualified = terminal == len(rows), valid == len(rows)
    strata = {}
    for name in ("seen_source_seed", "other_development_seed"):
        selected = [row for row in rows if row["development_stratum"] == name]
        successes = sum(row["valid_result"] and row["environment_success"] for row in selected)
        strata[name] = {"planned": len(selected), "terminal": sum(row["terminal"] for row in selected),
                        "valid_results": sum(row["valid_result"] for row in selected), "successes": successes,
                        "observed_success_fraction_planned": successes / len(selected) if selected else None}
    summary = {"schema": SCHEMA, "updated_at": _now(), "experiment_kind": "offline_development_replay",
               "is_model_benchmark": False, "manifest_sha256": manifest["identity_sha256"],
               "bundle_sha256": manifest["identity"]["bundle_sha256"],
               "planned_episodes": len(rows), "terminal_episodes": terminal, "valid_results": valid,
               "counts": counts, "valid_environment_successes": success,
               "observed_success_fraction_planned": success / len(rows),
               "completion_status_counts": {status: sum(row["valid_result"] and row["native_status"] == status
                                                        for row in rows) for status in sorted(VALID_STATUSES)},
               "complete": complete, "qualified_complete": qualified,
               "result_status": "complete_valid" if qualified else "complete_invalid" if complete else "partial",
               "development_strata": strata, "source_development_cost": bundle["source_development_cost"],
               "source_cost_accounting": "Once per frozen bundle, not multiplied by replay episodes.",
               "evaluation": {"verified_zero_api_episodes": valid, "counts_complete": qualified,
                              "model_calls_in_valid_results": 0, "tokens_in_valid_results": 0,
                              "network_requests_in_valid_results": 0,
                              "recorded_dispatches_in_valid_results": sum(row["recorded_dispatches"] or 0 for row in rows)},
               "episodes": [{key: value for key, value in row.items() if key != "result"} for row in rows],
               "notes": ["All planned development seeds remain in the denominator, including failures and missing evidence.",
                         "A recorded in-memory response dispatch is not a new model call.",
                         "The single source attempt per task is retained regardless of source success.",
                         "Source seed 0 is reported separately from other development seeds; none are held-out evaluation.",
                         "A complete native verdict is scored independently of runtime timeout or malformed status.",
                         "Terminal attempts are never replaced; unknown process state blocks continuation."]}
    _write_summary(out / "summary.json", summary)
    return summary


def episode_command(out: Path, cell: dict, implementation: dict) -> list[str]:
    return [implementation["environment"]["python_executable"], "-m", "repro.offline.episode",
            "--bundle", str(out / "source_bundle.json"), "--task", cell["task"], "--seed", str(cell["seed"]),
            "--out", str(out / cell["cell_id"]), "--offline-budget-s", str(cell["offline_budget_s"])]


def execute_campaign(out: Path, repo: Path, manifest: dict, bundle: dict, *, runner: Callable | None = None,
                     implementation_provider: Callable[[], dict] | None = None) -> dict:
    if runner is None:
        from repro.paired.process_watchdog import run_process
        runner = run_process
    if implementation_provider is None:
        from .identity import implementation_identity
        implementation_provider = implementation_identity
    identity = manifest["identity"]
    summary = summarize(out, manifest, bundle)
    if summary["counts"]["unknown_process"]:
        raise CampaignError("unknown prior process; no replacement or termination is inferred")
    for cell in identity["planned_cells"]:
        row = _cell_record(out, cell, manifest, bundle)
        if row["terminal"]:
            continue
        if row["state"] != "planned":
            raise CampaignError("unresolved prior attempt")
        if implementation_provider() != identity["implementation"]:
            raise CampaignError("replay source or environment changed after freeze")
        if hashlib.sha256((out / "source_bundle.json").read_bytes()).hexdigest() != identity["bundle_file_sha256"]:
            raise CampaignError("frozen source bundle changed after freeze")
        folder = out / cell["cell_id"]
        command = episode_command(out, cell, identity["implementation"])
        common = {"schema": SCHEMA, "cell_id": cell["cell_id"], "manifest_sha256": manifest["identity_sha256"],
                  "bundle_sha256": identity["bundle_sha256"]}
        _write_new(folder / "process.json", {**common, "launch_intent_at": _now(), "runner_pid": os.getpid(),
                   "child_pid": None, "command": command, "outer_timeout_s": cell["outer_timeout_s"]})
        try:
            execution = runner(command, cwd=repo, log_path=folder / "process.log", timeout_s=cell["outer_timeout_s"], env=None)
        except BaseException:
            summarize(out, manifest, bundle)
            raise
        _write_new(folder / "execution.json", {**execution, **common, "finished_at": _now()})
        summarize(out, manifest, bundle)
    return summarize(out, manifest, bundle)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--bundle", type=Path, required=True)
    result.add_argument("--out", type=Path, required=True)
    result.add_argument("--tasks", nargs="+", default=["all"])
    result.add_argument("--seeds", default="0")
    result.add_argument("--offline-budget-s", type=float, default=120)
    result.add_argument("--outer-grace-s", type=float, default=30)
    result.add_argument("--resume", action="store_true")
    mode = result.add_mutually_exclusive_group()
    mode.add_argument("--plan-only", action="store_true")
    mode.add_argument("--run", action="store_true")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        from .bundle import verify_runtime
        from .identity import implementation_identity
        if any(not math.isfinite(value) or value <= 0 for value in (args.offline_budget_s, args.outer_grace_s)):
            raise ValueError("offline budget and outer grace must be finite and positive")
        bundle_bytes = args.bundle.read_bytes()
        bundle = json.loads(bundle_bytes)
        verify_runtime(bundle)
        config = {"offline_budget_s": args.offline_budget_s, "outer_grace_s": args.outer_grace_s,
                  "development_only": True, "jobs": 1, "scheduling": "task_seed_serial"}
        plan = make_plan(list(TASKS) if args.tasks == ["all"] else args.tasks, parse_seeds(args.seeds), config)
        out, repo = args.out.resolve(), Path(__file__).resolve().parents[2]
        with suite_lock(out):
            manifest = prepare_manifest(out, config, plan, bundle, bundle_bytes, implementation_identity(), resume=args.resume)
            summary = execute_campaign(out, repo, manifest, bundle) if args.run else summarize(out, manifest, bundle)
        print(json.dumps({key: summary[key] for key in ("planned_episodes", "terminal_episodes", "counts",
              "valid_environment_successes", "complete", "qualified_complete", "development_strata")}, indent=2))
        return 0 if not args.run or summary["qualified_complete"] else 2
    except (CampaignError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"offline suite: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
