"""One isolated calibration/screening episode; use suite's outer watchdog."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import time

import repro.code_as_action  # initialize unchanged vendored import paths
from repro.offline.bundle import read, verify_runtime, write_new
from repro.offline.identity import digest
from repro.offline.runtime import RecordedTransport
from repro.paired.scene import capture_initial_state
from repro.efficiency.scenarios import TASKS, CONDITIONS, Recorder, apply_initial_geometry, specification


def execute(task, seed, condition, policy, out, bundle, candidate=None, ancestors=()):
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.openai_runtime import run_openai_agent
    from repro.repair.candidate import candidate_responses, validate_candidate, verify_source_parent
    if task not in TASKS or condition not in CONDITIONS or seed < 0:
        raise ValueError("invalid episode selection")
    verify_runtime(bundle)
    source = bundle["policies"][task]
    responses = source["responses"]
    if policy == "candidate":
        candidate = validate_candidate(candidate)
        verify_source_parent(candidate, bundle, ancestors=list(ancestors))
        if candidate["task"] != task:
            raise ValueError("candidate task mismatch")
        responses = candidate_responses(candidate)
    elif policy not in ("p0", "expert"):
        raise ValueError("unknown policy")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if {path.name for path in out.iterdir()} - {"process.log"}:
        raise FileExistsError("episode attempt already exists")
    from .suite import implementation
    identity = implementation()
    write_new(out / "attempt.json", {"task": task, "seed": seed, "condition": condition,
                                     "policy": policy, "implementation_sha256": digest(identity)})
    write_new(out / "implementation.json", identity)
    spec = specification(condition)
    write_new(out / "scenario.json", spec)
    if candidate is not None:
        write_new(out / "candidate.json", candidate)
        write_new(out / "ancestors.json", list(ancestors))
    result = {"schema": "pyrua-surrol-joint-episode-v1", "task": task, "seed": seed,
              "split": "development", "condition": condition, "policy": policy,
              "source_bundle_sha256": bundle["bundle_sha256"],
              "policy_sha256": digest(candidate) if candidate else digest(source) if policy == "p0" else "native-expert",
              "response_sequence_sha256": digest(responses) if policy != "expert" else None,
              "scenario_sha256": digest(spec), "implementation_sha256": digest(identity),
              "status": "boot_error", "error": None, "success": None,
              "model_calls": 0, "input_tokens": 0, "output_tokens": 0,
              "cached_input_tokens": 0, "model_wait_s": 0.0, "cost_usd": None,
              "source_generation_cost_ref": "bundle.source_development_cost",
              "candidate_generation_cost": None, "max_episode_steps": 50}
    backend = recorder = toolkit = None
    start = time.perf_counter()
    try:
        cell = host.Cell(task=task, seed=seed).with_budget()
        backend, _ = host.boot(cell, out)
        result["geometry"] = apply_initial_geometry(backend, spec)
        card = host.dump_card(backend, cell, out)
        result.update(capture_initial_state(backend, task=task, seed=seed, trajectory_seed=seed,
                                           images=card.images, out_dir=out / "host_diagnostics"))
        recorder = Recorder(backend, spec)
        workspace = out / "workspace"
        workspace.mkdir()
        result["startup_s"] = time.perf_counter()-start
        running = time.perf_counter()
        result["status"] = "execution_error"
        if policy == "expert":
            import numpy as np
            while not backend._success and not backend._truncated:
                action = backend._inner.get_oracle_action(backend._inner._get_obs())
                backend._step(np.clip(np.asarray(action), -1, 1))
            result["status"] = "completed"
        else:
            robo = host.robot_cls_for(task)(backend)
            toolkit = ArmToolkit(robo, arm="cells", workspace=workspace, max_turns=None,
                                 feedback=source["execution"]["feedback"], images=source["execution"]["images"])
            transport = RecordedTransport(responses, journal=out / "dispatch.jsonl")
            write_new(out / "recorded_responses.json", responses)
            previous = Path.cwd()
            try:
                os.chdir(workspace)
                generation = run_openai_agent(card.render(), list(card.images.values()), toolkit,
                    model="IN_MEMORY_RECORDED_RESPONSES", base_url="http://unused.invalid/v1", api_key=None,
                    max_turns=None, budget_s=120, out_dir=out / "native_replay", arm="cells",
                    max_tokens=8192, tool_choice=source["execution"]["tool_choice"],
                    nudges=source["execution"]["nudges"], retries=0, transport=transport,
                    should_stop=transport.exhausted, on_timeout=lambda: robo._stop_episode("timeout"))
            finally:
                os.chdir(previous)
            write_new(out / "generation.json", generation)
            result.update(status=generation["status"], responses_consumed=transport.consumed,
                          finish=toolkit.finish)
        result["execution_s"] = time.perf_counter()-running
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if isinstance(exc, KeyboardInterrupt):
            result["status"] = "interrupted"
    finally:
        if toolkit is not None:
            toolkit.robo._ledger.write_jsonl(out / "calls.jsonl")
            write_new(out / "tool_turns.json", toolkit.turns)
        if backend is not None:
            result.update(success=bool(backend.solved()), env_steps=backend.env_steps())
            if recorder is not None:
                result.update(recorder.metrics())
                write_new(out / "actions.json", recorder.actions)
                write_new(out / "public_trace.json", recorder.primitives)
                write_new(out / "final_state.json", recorder.states())
            with contextlib.suppress(Exception):
                backend.close()
        result["total_wall_s"] = time.perf_counter()-start
        result["evidence_sha256"] = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file() and p.name != "process.log"}
        write_new(out / "result.json", result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task", required=True, choices=TASKS)
    p.add_argument("--seed", required=True, type=int)
    p.add_argument("--condition", required=True, choices=CONDITIONS)
    p.add_argument("--policy", choices=("p0", "expert", "candidate"), required=True)
    p.add_argument("--candidate", type=Path)
    p.add_argument("--ancestor", type=Path, action="append", default=[])
    p.add_argument("--bundle", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    result = execute(args.task, args.seed, args.condition, args.policy, args.out,
                     read(args.bundle), read(args.candidate) if args.candidate else None,
                     [read(p) for p in args.ancestor])
    print(json.dumps({key: result.get(key) for key in ("task", "seed", "condition", "policy", "status", "success", "error")}))
    return 0 if result["error"] is None else 2


if __name__ == "__main__":
    raise SystemExit(main())
