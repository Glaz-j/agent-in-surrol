"""Fresh native-online episode with an optional GEPA operating-policy appendix.

No source policy is loaded. The historical native transport is reused solely
in its exact request-passthrough mode. Called by a budgeted, frozen dispatcher.
"""
from __future__ import annotations

import contextlib
import hashlib
import os
from pathlib import Path
import time

from .gepa_adapter import attach_policy, candidate_text, write_new


def run_episode(case: dict, candidate: dict[str, str], out: Path, *, base_url: str,
                api_key: str, provider=None) -> dict:
    """Execute one actual episode; output must be a new directory.

    A caller must apply the frozen experiment's case membership, aggregate
    development budget and outer process watchdog before dispatching this.
    This function enforces the common per-episode native limits only.
    """
    import repro.code_as_action
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.robots import get_adapter
    from pyrualean.openai_runtime import run_openai_agent
    from repro.paired.runtime import paired_prompts
    from repro.paired.scene import capture_initial_state, pinned_rng
    from repro.paired.suite import TASKS
    from repro.deployment.measurement import Recorder
    from repro.confirmation.transport import ScheduledTransport
    from repro.confirmation.protocol import implementation
    from repro.stress.scenarios import specification

    candidate_text(candidate)
    if case["task"] not in TASKS or type(case["seed"]) is not int or case["seed"] < 0:
        raise ValueError("invalid scene identity")
    if case.get("condition", "clean") != "clean":
        raise ValueError("first methods screen only implements clean scenes")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    backend = recorder = toolkit = transport = None
    execution_start = None
    result = {"schema": "online-methods-episode-v1", "case": case,
              "candidate": candidate, "status": "boot_error", "success": None,
              "error_type": None, "budget_s": 900, "model_call_cap": 40,
              "max_output_tokens": 8192, "provider_failed": False,
              "infrastructure_failed": False, "new_online_generation": True}
    identity = implementation()
    identity["online_method_sources"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                        for p in sorted(Path(__file__).parent.glob("*.py"))}
    write_new(out / "implementation.json", identity)
    write_new(out / "attempt.json", result)
    try:
        cell = host.Cell(case["task"], seed=case["seed"]).with_budget()
        with pinned_rng(case["seed"]) if case["task"] == "ActiveTrack" else contextlib.nullcontext():
            backend, _ = host.boot(cell, out)
        card = host.dump_card(backend, cell, out)
        result.update(capture_initial_state(backend, task=case["task"], seed=case["seed"],
                      trajectory_seed=case["seed"], images=card.images, out_dir=out / "host_diagnostics"))
        recorder = Recorder(backend, specification("clean"))
        robo = host.robot_cls_for(case["task"])(backend)
        workspace = out / "workspace"
        workspace.mkdir()
        toolkit = ArmToolkit(robo, arm="cells", workspace=workspace, max_turns=None,
                             feedback="pure", images="on-demand")
        transport = ScheduledTransport([], robo, recorder, task=case["task"],
                    bundle_sha=None, source_parent=None, method="online", out=out / "arbitration",
                    max_model_calls=40, max_local_retries=0, api_key=api_key,
                    base_url=base_url, provider=provider)
        prompts, common_hash = paired_prompts(card, get_adapter(cell.suite), budget_s=900,
                    model_reply_budget=40, max_decisions=None, feedback="pure", images="on-demand")
        native_prompt = prompts["cells"]
        prompt = attach_policy(native_prompt, candidate)
        for name, content in (("native_prompt.txt", native_prompt), ("prompt.txt", prompt)):
            (out / name).write_text(content, encoding="utf-8")
        result.update(common_context_sha256=common_hash,
                      native_prompt_sha256=hashlib.sha256(native_prompt.encode()).hexdigest(),
                      prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                      startup_s=time.perf_counter() - started, status="execution_error")
        previous = Path.cwd()
        execution_start = time.perf_counter()
        try:
            os.chdir(workspace)
            generation = run_openai_agent(prompt, list(card.images.values()), toolkit, model="gpt-6-astra",
                    base_url=base_url, api_key=None, max_turns=None, budget_s=900,
                    out_dir=out / "native_runtime", arm="cells", max_tokens=8192,
                    extra_body={"reasoning_effort": "high"}, tool_choice="required", nudges=0, retries=0,
                    transport=transport, should_stop=transport.stopped,
                    on_timeout=lambda: robo._stop_episode("timeout"))
        finally:
            os.chdir(previous)
        write_new(out / "generation.json", generation)
        result.update(status=generation["status"], finish=toolkit.finish)
    except BaseException as exc:
        result["error_type"] = type(exc).__name__
        result["infrastructure_failed"] = True
    finally:
        if execution_start is not None:
            result["execution_s"] = time.perf_counter() - execution_start
        if transport is not None:
            result["accounting"] = transport.accounting()
            result["model_calls"] = transport.model_calls
            result["provider_failed"] = transport.failed
            if transport.failed:
                result["status"] = "provider_error"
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
        result["total_wall_s"] = time.perf_counter() - started
        result["evidence_sha256"] = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
                                     for p in sorted(out.rglob("*")) if p.is_file() and p.name != "process.log"}
        write_new(out / "result.json", result)
    return result


def main():
    import argparse
    import json
    from .study import validate_freeze
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dispatch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    dispatch = json.loads(args.dispatch.read_bytes())
    freeze = validate_freeze(dispatch["freeze"])
    if dispatch["case"] not in freeze["cases"] or dispatch["case"]["split"] == "screen":
        raise ValueError("case outside frozen development partition")
    result = run_episode(dispatch["case"], dispatch["candidate"], args.out,
                         base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ["OPENAI_API_KEY"])
    return 0 if result["status"] == "completed" and not result["infrastructure_failed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
