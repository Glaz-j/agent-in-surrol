"""Native offline execution with explicit program, monitor and scenario factors."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import time

import repro.code_as_action
from repro.offline.bundle import read, verify_runtime, write_new
from repro.offline.identity import digest
from repro.efficiency.scenarios import Recorder, apply_initial_geometry, TASKS
from repro.paired.scene import capture_initial_state
from .blocks import segment
from .transport import ArbitrationTransport
from repro.repair.candidate import candidate_responses, validate_candidate, verify_source_parent
from repro.stress.scenarios import specification, CONDITIONS


def run(args):
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.openai_runtime import run_openai_agent
    from .suite import implementation
    bundle = read(args.bundle)
    verify_runtime(bundle)
    source = bundle["policies"][args.task]
    candidate = validate_candidate(read(args.candidate)) if args.candidate else None
    if candidate:
        verify_source_parent(candidate, bundle, ancestors=[])
        if candidate["task"] != args.task:
            raise ValueError("candidate task mismatch")
    original = candidate_responses(candidate) if candidate else source["responses"]
    responses, mapping = segment(original, args.blocks)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if {p.name for p in out.iterdir()} - {"process.log"}:
        raise FileExistsError("attempt exists")
    identity, spec = implementation(), specification(args.condition)
    write_new(out / "implementation.json", identity)
    write_new(out / "scenario.json", spec)
    write_new(out / "blocks.json", {"responses": responses, "mapping": mapping})
    if candidate:
        write_new(out / "candidate.json", candidate)
    result = {"schema": "guarded-runtime-episode-v1", "task": args.task, "seed": args.seed,
              "condition": args.condition, "policy": args.policy, "method": args.method, "blocks": args.blocks,
              "split": "development", "source_bundle_sha256": bundle["bundle_sha256"],
              "candidate_sha256": candidate["candidate_sha256"] if candidate else None,
              "response_sequence_sha256": digest(responses), "implementation_sha256": digest(identity),
              "scenario_sha256": digest(spec), "max_episode_steps": 50,
              "status": "boot_error", "error": None, "success": None, "model_calls": 0,
              "cost_usd": None, "source_generation_cost_ref": "bundle.source_development_cost"}
    write_new(out / "attempt.json", result)
    backend = recorder = toolkit = transport = None
    started = time.perf_counter()
    try:
        cell = host.Cell(args.task, seed=args.seed).with_budget()
        backend, _ = host.boot(cell, out)
        result["geometry"] = apply_initial_geometry(backend, spec)
        card = host.dump_card(backend, cell, out)
        result.update(capture_initial_state(backend, task=args.task, seed=args.seed, trajectory_seed=args.seed,
                                           images=card.images, out_dir=out / "host_diagnostics"))
        recorder = Recorder(backend, spec)
        result["startup_s"] = time.perf_counter()-started
        active = time.perf_counter()
        if args.method == "expert":
            import numpy as np
            while not backend._success and not backend._truncated:
                action = backend._inner.get_oracle_action(backend._inner._get_obs())
                backend._step(np.clip(np.asarray(action), -1, 1))
            result["status"] = "completed"
            result["accounting"] = {"model_calls": 0, "local_retries": 0, "total_tokens": 0, "model_wait_s": 0.0}
        else:
            robo = host.robot_cls_for(args.task)(backend)
            workspace = out / "workspace"
            workspace.mkdir()
            toolkit = ArmToolkit(robo, arm="cells", workspace=workspace, max_turns=None,
                                 feedback="pure", images="on-demand")
            transport = ArbitrationTransport(responses, robo, recorder, method=args.method,
                                             out=out / "arbitration", max_model_calls=0)
            previous = Path.cwd()
            try:
                os.chdir(workspace)
                generation = run_openai_agent(card.render(), list(card.images.values()), toolkit,
                    model="OFFLINE_STRESS_PROGRAM", base_url="http://unused.invalid/v1", api_key=None,
                    max_turns=None, budget_s=120, out_dir=out / "native_runtime", arm="cells", max_tokens=8192,
                    tool_choice="required", nudges=0, retries=0, transport=transport,
                    should_stop=transport.stopped, on_timeout=lambda: robo._stop_episode("timeout"))
            finally:
                os.chdir(previous)
            write_new(out / "generation.json", generation)
            result.update(status=generation["status"], finish=toolkit.finish)
        result["execution_s"] = time.perf_counter()-active
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        if transport is not None:
            result["accounting"] = transport.accounting()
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
        result["total_wall_s"] = time.perf_counter()-started
        result["evidence_sha256"] = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file() and p.name != "process.log"}
        write_new(out / "result.json", result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task", choices=TASKS, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--condition", choices=CONDITIONS, required=True)
    p.add_argument("--policy", required=True)
    p.add_argument("--method", choices=("expert", "fixed", "retry_flags", "retry_progress", "retry_contract"), required=True)
    p.add_argument("--blocks", choices=("long", "short", "adaptive", "guarded"), default="adaptive")
    p.add_argument("--candidate", type=Path)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.seed < 0 or args.method == "expert" and args.candidate:
        p.error("invalid seed/expert candidate")
    result = run(args)
    print(json.dumps({k:result.get(k) for k in ("task", "seed", "policy", "success", "status", "error")}))
    return 0 if result["error"] is None and result["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
