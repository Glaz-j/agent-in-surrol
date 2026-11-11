"""One isolated offline policy replay, with the native parser and evaluator."""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
from pathlib import Path
import time

import repro.code_as_action
from .bundle import read, verify_runtime, write_new
from repro.offline.runtime import RecordedTransport


def replay(bundle, task: str, seed: int, out: Path, *, offline_budget_s: float = 120):
    """The suite supplies the external process watchdog and immutable plan."""
    verify_runtime(bundle)
    if task not in bundle["policies"] or seed != bundle["source_seed"]:
        raise ValueError("source parity replays require the actual source seed")
    if not math.isfinite(offline_budget_s) or offline_budget_s <= 0:
        raise ValueError("offline wall budget must be finite and positive")
    policy = bundle["policies"][task]
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if {p.name for p in out.iterdir()} - {"process.json", "process.log"}:
        raise FileExistsError("refusing to replace an existing replay attempt")
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.openai_runtime import run_openai_agent
    from repro.paired.scene import capture_initial_state, pinned_rng

    started = time.perf_counter()
    protocol = {"schema": "pyrua-surrol-cohort-replay-protocol-v1", "task": task, "seed": seed,
        "bundle_sha256": bundle["bundle_sha256"], "response_sequence_sha256": policy["response_sequence_sha256"],
        "transport": "in_memory_recorded_responses", "model": "IN_MEMORY_RECORDED_RESPONSES", "retries": 0,
        "offline_budget_s": offline_budget_s, "source_online_budget_s": policy["execution"]["online_budget_s"],
        "max_episode_steps": policy["execution"]["max_episode_steps"], "max_turns": None, "max_tokens": 8192,
        "feedback": policy["execution"]["feedback"], "images": policy["execution"]["images"],
        "tool_choice": policy["execution"]["tool_choice"], "nudges": policy["execution"]["nudges"]}
    write_new(out / "protocol.json", protocol)
    result = {"schema": "pyrua-surrol-cohort-replay-episode-v1", "task": task, "seed": seed, "split": "development",
        "development_stratum": "seen_source_seed" if seed == policy["source_seed"] else "other_development_seed",
        "bundle_sha256": bundle["bundle_sha256"], "response_sequence_sha256": policy["response_sequence_sha256"],
        "source_cell_id": policy["source_cell_id"], "source_development_cost_ref": "bundle.policies[task].source_development_cost",
        "evaluation_model_calls": 0, "evaluation_tokens": 0, "network_requests": 0,
        "offline_budget_s": offline_budget_s, "online_source_budget_s": policy["execution"]["online_budget_s"],
        "max_episode_steps": policy["execution"]["max_episode_steps"], "env_steps": None,
        "status": "boot_error", "environment_success": None, "error": None, "finish": None,
        "native_dispatch": None, "protocol": protocol,
        "notes": ["This is a frozen generated-code baseline, not RSI or policy optimization.",
                  "Offline wall budget is separate; source model latency/timing is not reproduced.",
                  "Whole assistant sequence is fixed; only generated code can condition on current robot observations.",
                  "The in-memory transport ignores the new prompt; this is not a new planner information-condition experiment.",
                  "A source finish summary can be stale; only the current backend verdict determines success.",
                  "Zero HTTP is an implementation/log consistency claim, not an independent packet capture."]}
    backend = toolkit = None
    transport = RecordedTransport(policy["responses"], journal=out / "dispatch.jsonl")
    try:
        cell = host.Cell(task=task, seed=seed, max_episode_steps=policy["execution"]["max_episode_steps"]).with_budget()
        if cell.budget != policy["execution"]["max_episode_steps"]:
            raise ValueError("native evaluator horizon differs from source")
        with pinned_rng(seed) if task == "ActiveTrack" else contextlib.nullcontext():
            backend, _ = host.boot(cell, out)
        card = host.dump_card(backend, cell, out)
        initial = capture_initial_state(backend, task=task, seed=seed, trajectory_seed=seed,
                                        images=card.images, out_dir=out / "host_diagnostics")
        result.update(initial)
        if seed == policy["source_seed"]:
            evidence = policy["source_pair_evidence"]
            for key in ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images"):
                if initial[key] != evidence[key]:
                    raise ValueError(f"source replay initial state differs from the source: {key}")
        workspace = out / "workspace"
        workspace.mkdir()
        robo = host.robot_cls_for(task)(backend)
        toolkit = ArmToolkit(robo, arm="cells", workspace=workspace, max_turns=None,
                             feedback=protocol["feedback"], images=protocol["images"])
        result["startup_s"] = time.perf_counter() - started
        result["status"] = "replay_error"
        write_new(out / "initial.json", result)
        (out / "replay_prompt.txt").write_text(card.render(), encoding="utf-8")
        previous = Path.cwd()
        try:
            os.chdir(workspace)
            generation = run_openai_agent(card.render(), list(card.images.values()), toolkit,
                model=protocol["model"], base_url="http://unused.invalid/v1", api_key=None,
                max_turns=None, budget_s=offline_budget_s, out_dir=out / "native_replay", arm="cells",
                max_tokens=8192, tool_choice=protocol["tool_choice"], nudges=protocol["nudges"], retries=0,
                transport=transport, should_stop=transport.exhausted, on_timeout=lambda: robo._stop_episode("timeout"))
        finally:
            os.chdir(previous)
        # Native events are lazy; an empty recorded policy can legitimately
        # perform zero dispatches. Preserve that as an explicit empty journal.
        events = out / "native_replay/openai_events.jsonl"
        if not events.exists():
            events.open("x", encoding="utf-8").close()
        write_new(out / "native_replay/generation.json", generation)
        result.update(status=generation["status"], native_dispatch=generation,
                      environment_success=bool(backend.solved()), finish=toolkit.finish)
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if isinstance(exc, KeyboardInterrupt):
            result["status"] = "interrupted"
    finally:
        result["recorded_responses_consumed"] = transport.consumed
        result["recorded_responses_available"] = len(policy["responses"])
        if toolkit is not None:
            result["primitive_calls"] = len(toolkit.robo._ledger)
            result["stateful_primitive_calls"] = toolkit.robo._ledger.stateful_calls()
            result["interface_calls_executed"] = sum(t["tool"] != "finish" for t in toolkit.turns)
            result["finish_calls_executed"] = sum(t["tool"] == "finish" for t in toolkit.turns)
            toolkit.robo._ledger.write_jsonl(out / "calls.jsonl")
            write_new(out / "tool_turns.json", toolkit.turns)
        if backend is not None:
            result["env_steps"] = backend.env_steps()
            result["environment_success"] = bool(backend.solved())
            with contextlib.suppress(Exception):
                backend.close()
        result["wall_s"] = time.perf_counter() - started
        import hashlib
        result["evidence_sha256"] = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file() and p.name != "process.log"}
        write_new(out / "result.json", result)
    return result


def main(argv=None):
    from repro.paired.suite import TASKS
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--task", choices=TASKS, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--offline-budget-s", type=float, default=120)
    args = p.parse_args(argv)
    result = replay(read(args.bundle), args.task, args.seed, args.out, offline_budget_s=args.offline_budget_s)
    print(json.dumps({k: result[k] for k in ("task", "seed", "status", "environment_success")}))
    return 0 if result["status"] in ("completed", "timeout", "malformed") else 2


if __name__ == "__main__":
    raise SystemExit(main())
