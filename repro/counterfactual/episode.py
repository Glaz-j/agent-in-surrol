"""Replay public primitive prefixes; never pretend saveState restores Python state."""
import argparse
import contextlib
import copy
import hashlib
import json
from pathlib import Path
import time

import repro.code_as_action
from repro.efficiency.scenarios import Recorder, apply_initial_geometry
from repro.offline.bundle import read, verify_runtime, write_new
from repro.offline.identity import digest
from repro.paired.scene import capture_initial_state, jsonable


def checkpoint(backend):
    import pybullet as p
    bodies = []
    for index in range(p.getNumBodies()):
        body = p.getBodyUniqueId(index)
        bodies.append({"body": body, "pose": p.getBasePositionAndOrientation(body),
                       "velocity": p.getBaseVelocity(body),
                       "joints": [p.getJointState(body,j) for j in range(p.getNumJoints(body))]})
    return jsonable({"bodies": bodies, "constraints": [p.getConstraintInfo(p.getConstraintUniqueId(i))
                    for i in range(p.getNumConstraints())], "contacts": p.getContactPoints(),
                    "observation": backend._obs, "step": backend.env_steps(),
                    "success": backend._success, "truncated": backend._truncated})


def extra_command(event, states, variant):
    if variant == "baseline":
        return None
    if event["name"] not in ("move_to", "move_to_both"):
        raise ValueError("unreviewed local diagnostic primitive")
    available = max(0, min(4 if variant == "extra4" else 2, states[0]["steps_left"]-2))
    if not available or states[0]["success"] or states[0]["truncated"]:
        return None
    arguments = copy.deepcopy(event["arguments"])
    arguments["max_steps"] = available
    if variant == "fast2":
        scale = states[0]["world_scale"]
        arguments["step_clip"] = min(.01*scale, 1.3*(arguments.get("step_clip") or .004*scale))
    return {"name": event["name"], "arguments": arguments}


def run(args):
    from pyrualean.hosts import surrol_native as host
    from .suite import implementation
    source = read(args.source / "result.json")
    trace_raw = (args.source / "public_trace.json").read_bytes()
    if hashlib.sha256(trace_raw).hexdigest() != source["evidence_sha256"]["public_trace.json"]:
        raise ValueError("source trace changed")
    trace = json.loads(trace_raw)
    if not 0 <= args.event < len(trace):
        raise ValueError("checkpoint event outside trace")
    spec = read(args.source / "scenario.json")
    bundle = read(args.bundle)
    verify_runtime(bundle)
    if bundle["bundle_sha256"] != source["source_bundle_sha256"]:
        raise ValueError("source runtime bundle")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if {p.name for p in out.iterdir()} - {"process.log"}:
        raise FileExistsError("attempt exists")
    identity = implementation()
    write_new(out / "implementation.json", identity)
    write_new(out / "scenario.json", spec)
    result = {"schema": "prefix-counterfactual-v1", "task": source["task"], "seed": source["seed"],
              "condition": source["condition"], "variant": args.variant, "checkpoint_event": args.event,
              "source_result_sha256": hashlib.sha256((args.source / "result.json").read_bytes()).hexdigest(),
              "source_trace_sha256": hashlib.sha256(trace_raw).hexdigest(), "implementation_sha256": digest(identity),
              "status": "boot_error", "error": None, "model_calls": 0, "input_tokens": 0, "output_tokens": 0,
              "source_success": source["success"], "source_steps": source["env_steps"]}
    write_new(out / "attempt.json", result)
    backend = recorder = None
    started = time.perf_counter()
    try:
        cell = host.Cell(source["task"], seed=source["seed"]).with_budget()
        backend, _ = host.boot(cell, out)
        apply_initial_geometry(backend, spec)
        card = host.dump_card(backend, cell, out)
        result.update(capture_initial_state(backend, task=source["task"], seed=source["seed"], trajectory_seed=source["seed"],
                                           images=card.images, out_dir=out / "host_diagnostics"))
        for key in ("initial_scene_sha256", "initial_observation_sha256"):
            if result[key] != source[key]:
                raise ValueError("source initial state mismatch")
        recorder = Recorder(backend, spec)
        active = time.perf_counter()
        for event in trace[:args.event+1]:
            backend.execute_tool(event["name"], copy.deepcopy(event["arguments"]))
        result["prefix_wall_s"] = time.perf_counter()-active
        result["prefix_steps"] = backend.env_steps()
        # Exact action and public-state equality against the original native
        # program must hold before any alternative is attempted.
        source_actions = read(args.source / "actions.json")
        if recorder.actions != source_actions[:backend.env_steps()]:
            raise ValueError("native prefix action mismatch")
        if recorder.states() != trace[args.event]["after"]:
            raise ValueError("native prefix public-state mismatch")
        saved = checkpoint(backend)
        write_new(out / "checkpoint.json", saved)
        result["checkpoint_sha256"] = digest(saved)
        result["prefix_verified"] = True
        command = extra_command(trace[args.event], recorder.states(), args.variant)
        write_new(out / "intervention.json", command)
        before = backend.env_steps()
        if command:
            backend.execute_tool(command["name"], command["arguments"])
        result["intervention_steps"] = backend.env_steps()-before
        # This is a controlled primitive continuation. Targets in the archived
        # suffix are held fixed; no claim of re-executed Python branching.
        for event in trace[args.event+1:]:
            backend.execute_tool(event["name"], copy.deepcopy(event["arguments"]))
        result["execution_wall_s"] = time.perf_counter()-active
        if args.variant == "baseline":
            if recorder.actions != source_actions or recorder.states() != read(args.source / "final_state.json"):
                raise ValueError("full native primitive replay mismatch")
            result["full_replay_verified"] = True
        result["status"] = "completed"
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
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
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--event", type=int, required=True)
    p.add_argument("--variant", choices=("baseline", "extra2", "extra4", "fast2"), required=True)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = run(args)
    print(json.dumps({k: result.get(k) for k in ("success", "env_steps", "prefix_verified", "error")}))
    return 0 if result["error"] is None else 2


if __name__ == "__main__":
    main()
