"""One isolated evaluation episode; the dispatcher supplies the outer watchdog."""
from __future__ import annotations
import contextlib
import hashlib
import os
from pathlib import Path
import time
import traceback

from . import METHODS, EFFORTS
from .transport import MeteredTransport, write_new


def run_episode(case, out, *, base_url, api_key, provider=None):
    import repro.code_as_action
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.robots import get_adapter
    from repro.paired.primitive_tools import PrimitiveToolkit
    from repro.paired.scene import capture_initial_state, pinned_rng
    from repro.paired.suite import TASKS, runtime_environment
    from repro.deployment.measurement import Recorder
    from repro.stress.scenarios import specification
    from repro.budget_pilot.episode import CompletionClock
    from .prompts import build_prompts
    from .methods import run_method
    from .react import ReActToolkit

    if (case["method"] not in METHODS or case["effort"] not in EFFORTS or case["task"] not in TASKS
            or type(case["seed"]) is not int or case["seed"] < 0
            or case["condition"] not in ("clean", "rewrite", "attenuation")):
        raise ValueError("unsupported episode configuration")
    if case["condition"] == "rewrite" and (type(case.get("language_variant")) is not int or case["language_variant"] not in (0, 1)):
        raise ValueError("unregistered language variant")
    if case["condition"] == "attenuation" and case.get("attenuation_gain") not in (.5, .75):
        raise ValueError("unregistered attenuation gain")
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    result = {"schema": "surrol-agent-evaluation-episode-v1", "case": case,
              "status": "boot_error", "success": None, "host_error_type": None,
              "provider_failed": False, "new_online_generation": True,
              "cross_episode_memory": False, "budget_s": 900, "max_requests": 100}
    write_new(out / "attempt.json", result)
    write_new(out / "runtime_environment.json", runtime_environment())
    started = time.perf_counter()
    backend = recorder = toolkit = meter = None
    measurement = CompletionClock()
    try:
        cell = host.Cell(case["task"], seed=case["seed"]).with_budget()
        with pinned_rng(case["seed"]) if case["task"] == "ActiveTrack" else contextlib.nullcontext():
            backend, _ = host.boot(cell, out)
        if case["condition"] == "rewrite":
            from repro.agent_evaluation_panels.language import apply_instruction
            result["language_intervention"] = apply_instruction(backend, case["language_variant"])
        card = host.dump_card(backend, cell, out)
        result.update(capture_initial_state(backend, task=case["task"], seed=case["seed"],
            trajectory_seed=case["seed"], images=card.images, out_dir=out / "host_diagnostics"))
        if case["condition"] == "attenuation":
            from repro.agent_evaluation_panels.attenuation import Recorder as AttenuationRecorder
            recorder = AttenuationRecorder(backend, case["attenuation_gain"])
        else:
            recorder = Recorder(backend, specification("clean"))
        measurement.attach(backend)
        robo = host.robot_cls_for(case["task"])(backend)
        workspace = out / "workspace"
        workspace.mkdir()
        kwargs = {"workspace": workspace, "feedback": "pure", "images": "on-demand", "max_turns": None}
        toolkit = (ReActToolkit(robo, **kwargs) if case["method"] == "react" else
                   PrimitiveToolkit(robo, **kwargs) if case["method"] == "direct" else
                   ArmToolkit(robo, arm="cells", **kwargs))
        prompts, metadata = build_prompts(card, get_adapter(cell.suite))
        prompt = prompts[case["method"]]
        (out / "prompt.txt").write_text(prompt, encoding="utf-8")
        write_new(out / "prompt_metadata.json", metadata)
        result["common_context_sha256"] = metadata["common_context_sha256"]
        meter = MeteredTransport(out=out / "requests", base_url=base_url, api_key=api_key,
                                 effort=case["effort"], provider=provider)
        measurement.agent_start = meter.started
        result["startup_s"] = meter.started - started
        previous = Path.cwd()
        try:
            os.chdir(workspace)
            generation = run_method(case["method"], prompt, list(card.images.values()), toolkit, meter,
                                    out / "runtime")
        finally:
            os.chdir(previous)
            measurement.agent_end = time.perf_counter()
        write_new(out / "generation.json", generation)
        result.update(status=generation["status"], finish=toolkit.finish)
    except Exception as exc:
        result.update(status="host_error", host_error_type=type(exc).__name__)
        # No exception text: provider failures may contain sensitive data.
        write_new(out / "host_error_context.json", {"frames": [
            {"file": frame.filename, "line": frame.lineno, "function": frame.name}
            for frame in traceback.extract_tb(exc.__traceback__)]})
    finally:
        if meter is not None:
            result.update(accounting=meter.accounting(), provider_failed=meter.failed)
        if toolkit is not None:
            if hasattr(toolkit, "thoughts"):
                result["explicit_think_actions"] = len(toolkit.thoughts)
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
        result["timing"] = measurement.result(case["task"])
        result["total_wall_s"] = time.perf_counter() - started
        result["evidence_sha256"] = {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file()}
        write_new(out / "result.json", result)
    return result


if __name__ == "__main__":
    import argparse
    import json
    from .study import validate
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--index", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    plan = validate(args.protocol)
    if not 0 <= args.index < len(plan["cases"]):
        raise ValueError("case outside frozen phase")
    result = run_episode(plan["cases"][args.index], args.out,
        base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ["OPENAI_API_KEY"])
    print(json.dumps({k: result[k] for k in ("case", "status", "success", "host_error_type")}))
    raise SystemExit(2 if result["host_error_type"] or result["provider_failed"] else 0)
