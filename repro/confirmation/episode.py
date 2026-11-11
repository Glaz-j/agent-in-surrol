"""One native-runtime arbitration episode; outer process watchdog required."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import time

import repro.code_as_action
from repro.offline.bundle import read, write_new
from .program import verify_source, parameterize, configuration, POLICIES, ECM_TASKS
from repro.offline.identity import digest
from repro.efficiency.scenarios import apply_initial_geometry
from repro.paired.suite import TASKS
from repro.deployment.measurement import Recorder
from repro.stress.scenarios import specification, CONDITIONS
from repro.paired.scene import capture_initial_state, pinned_rng
from repro.guarded.blocks import segment
from .transport import ScheduledTransport


def run(args):
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.openai_runtime import run_openai_agent
    from pyrualean.robots import get_adapter
    from repro.paired.runtime import paired_prompts
    from .protocol import implementation
    bundle = read(args.bundle)
    verify_source(bundle)
    config = configuration(args.task, args.policy)
    args.method, args.blocks = config["method"], config["blocks"]
    args.max_model_calls = config["model_call_cap"]
    args.budget_s = 900 if args.max_model_calls else 120
    source = bundle["policies"][args.task]
    transformed, changed_calls = parameterize(source["responses"], args.task, config["factor"])
    responses, mapping = segment(transformed, args.blocks)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if {p.name for p in out.iterdir()} - {"process.log"}:
        raise FileExistsError("attempt exists")
    identity = implementation()
    write_new(out / "implementation.json", identity)
    write_new(out / "blocks.json", {"responses": responses, "mapping": mapping})
    spec = specification(args.condition)
    write_new(out / "scenario.json", spec)
    result = {"schema": "confirmation-runtime-episode-v1", "task": args.task, "seed": args.seed,
              "condition": args.condition, "method": args.method, "blocks": args.blocks,
              "policy": args.policy, "configuration": config, "source_seed": source["source_seed"],
              "parameterized_calls": changed_calls,
              "split": args.stage, "max_model_calls": args.max_model_calls,
              "max_local_retries": 2, "source_bundle_sha256": bundle["bundle_sha256"],
              "source_policy_sha256": digest(source), "response_sequence_sha256": digest(responses),
              "implementation_sha256": digest(identity), "scenario_sha256": digest(spec),
              "status": "boot_error", "error": None, "success": None,
              "max_episode_steps": source["execution"]["max_episode_steps"], "cost_usd": None, "source_generation_cost_ref": "bundle.policies[task].source_development_cost"}
    write_new(out / "attempt.json", result)
    start = time.perf_counter()
    backend = recorder = toolkit = transport = None
    try:
        cell = host.Cell(args.task, seed=args.seed).with_budget()
        with pinned_rng(args.seed) if args.task == "ActiveTrack" else contextlib.nullcontext():
            backend, _ = host.boot(cell, out)
        result["geometry"] = apply_initial_geometry(backend, spec)
        card = host.dump_card(backend, cell, out)
        result.update(capture_initial_state(backend, task=args.task, seed=args.seed, trajectory_seed=args.seed,
                                           images=card.images, out_dir=out / "host_diagnostics"))
        recorder = Recorder(backend, spec)
        robo = host.robot_cls_for(args.task)(backend)
        workspace = out / "workspace"
        workspace.mkdir()
        toolkit = ArmToolkit(robo, arm="cells", workspace=workspace, max_turns=None, feedback="pure", images="on-demand")
        transport = ScheduledTransport(responses, robo, recorder, task=args.task,
                                         bundle_sha=bundle["bundle_sha256"], source_parent=digest(source), method=args.method, out=out / "arbitration",
                                         max_model_calls=args.max_model_calls, api_key=os.environ.get("OPENAI_API_KEY"),
                                         base_url=args.base_url)
        prompts, common_hash = paired_prompts(card, get_adapter(cell.suite), budget_s=args.budget_s,
            model_reply_budget=max(1, args.max_model_calls), max_decisions=None, feedback="pure", images="on-demand")
        prompt = prompts["cells"] + "\n\n# Cached-program execution\nSome assistant Python calls may be supplied by a frozen program or bounded local continuation. " \
            "These local calls do not consume the online model-call budget. If asked to take over, complete the remaining task from the live state. " \
            "Use only the documented public robot interface; do not inspect files, environment variables, private attributes, seeds, or host metadata."
        if args.policy == "online":
            prompt = prompts["cells"]  # Exact native paired prompt; no cached-program message.
        (out / "prompt.txt").write_text(prompt, encoding="utf-8")
        result.update(common_context_sha256=common_hash, prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                      startup_s=time.perf_counter()-start, status="execution_error")
        previous = Path.cwd()
        active = time.perf_counter()
        try:
            os.chdir(workspace)
            generation = run_openai_agent(prompt, list(card.images.values()), toolkit, model="gpt-6-astra",
                base_url=args.base_url, api_key=None, max_turns=None, budget_s=args.budget_s,
                out_dir=out / "native_runtime", arm="cells", max_tokens=8192,
                extra_body={"reasoning_effort": "high"}, tool_choice="required", nudges=0, retries=0,
                transport=transport, should_stop=transport.stopped, on_timeout=lambda: robo._stop_episode("timeout"))
        finally:
            os.chdir(previous)
        write_new(out / "generation.json", generation)
        result.update(status=generation["status"], finish=toolkit.finish, execution_s=time.perf_counter()-active)
    except BaseException as exc:
        # Error messages may contain provider payloads. Retain type only here;
        # provider request/response evidence has its own credential checks.
        result["error"] = {"type": type(exc).__name__}
    finally:
        if transport is not None:
            result["accounting"] = transport.accounting()
            if transport.failed:
                result["status"] = "provider_error"
            result["protocol_error"] = transport.protocol_error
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
    p.add_argument("--task", choices=TASKS, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--condition", choices=CONDITIONS, required=True)
    p.add_argument("--policy", choices=POLICIES, required=True)
    p.add_argument("--stage", choices=("parity", "confirmation"), required=True)
    p.add_argument("--base-url", default="http://127.0.0.1:18317/v1")
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--freeze", type=Path)
    args = p.parse_args()
    if args.stage == "parity":
        if args.seed not in (0,1,2) or args.policy != "p0" or args.condition != "clean":
            p.error("parity permits only the original three source scenes")
    else:
        from .protocol import validate_freeze
        if args.freeze is None:
            p.error("a frozen independent protocol is required")
        freeze = validate_freeze(args.freeze)
        matching = [c for c in freeze["cases"] if all(c[k] == getattr(args,k) for k in ("task","seed","condition","policy"))
                    and (Path(__file__).resolve().parents[2] / c["bundle_path"]).resolve() == args.bundle.resolve()]
        if len(matching) != 1:
            p.error("episode is outside the frozen confirmation matrix")
    result = run(args)
    print(json.dumps({k: result.get(k) for k in ("task", "seed", "method", "blocks", "success", "status", "error")}))
    return 0 if result["error"] is None and result["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
