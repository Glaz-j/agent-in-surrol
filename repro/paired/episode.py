"""One paired-protocol episode. The suite supplies the outer process watchdog."""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

from . import CORRECTION_VERSION, INFORMATION_CONDITION
from .scene import capture_initial_state, pinned_rng


def _write(path: Path, payload):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def fake_transport(url, body, timeout_s):
    """Plumbing check only: zero provider usage and no task-solving behavior."""
    del url, body, timeout_s
    return 200, {"model": "FAKE_NO_PROVIDER", "choices": [{"finish_reason": "tool_calls", "message": {
        "tool_calls": [{"id": "fake_finish", "type": "function", "function": {
            "name": "finish", "arguments": json.dumps({"status": "stuck", "summary": "No-provider plumbing smoke."})}}]
    }}]}


def run_episode(args, *, transport=None) -> dict:
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.robots import get_adapter
    from pyrualean.openai_runtime import httpx_transport
    from .primitive_tools import PrimitiveToolkit
    from .runtime import paired_prompts, run_paired_runtime

    root = args.out.resolve()
    # suite writes launch intent and watchdog opens its fresh log before launch.
    root.mkdir(parents=True, exist_ok=True)
    existing = {p.name for p in root.iterdir()}
    if existing - {"process.json", "process.log"}:
        raise FileExistsError(f"refusing to overwrite episode directory: {root}")
    started = time.perf_counter()
    result = {
        "schema": "pyrua-surrol-paired-episode-v1", "task": args.task, "seed": args.seed,
        "interface": args.interface, "model": args.model, "fake": args.fake,
        "status": "boot_error", "environment_success": False, "error": None,
        "accounting": {}, "generation": {}, "protocol": {},
        "initial_scene_sha256": None, "initial_observation_sha256": None, "initial_images": [],
        "trajectory_seed": args.trajectory_seed if args.task == "ActiveTrack" else None,
        "trajectory_sha256": None, "common_context_sha256": None, "tool_schema_sha256": None,
        "correction_version": args.correction_version, "max_episode_steps": None,
        "information_condition": INFORMATION_CONDITION,
        "notes": ["Legacy adapter exact observations and expert task knowledge are shared by both interfaces.",
                  "40 valid model replies is distinct from the historical 40 non-finish interface calls.",
                  "Initial host diagnostics are not exposed to policy.",
                  "Fake runs test plumbing only and are never Astra measurements."] if args.fake else [
                  "Legacy adapter exact observations and expert task knowledge are shared by both interfaces.",
                  "40 valid model replies is distinct from the historical 40 non-finish interface calls.",
                  "Initial host diagnostics are not exposed to policy."],
    }
    backend = toolkit = None
    runtime_dir = root / "runtime"
    try:
        cell = host.Cell(task=args.task, seed=args.seed).with_budget()
        result["max_episode_steps"] = cell.budget
        # Restrict the global seed(None) patch to boot, before policy construction.
        pin = pinned_rng(args.trajectory_seed) if args.task == "ActiveTrack" else contextlib.nullcontext()
        with pin:
            backend, _ = host.boot(cell, root)
        card = host.dump_card(backend, cell, root)
        result.update(capture_initial_state(backend, task=args.task, seed=args.seed,
                                            trajectory_seed=args.trajectory_seed,
                                            images=card.images, out_dir=root / "host_diagnostics"))
        metadata = {}
        prompts, common_hash = paired_prompts(card, get_adapter(cell.suite), budget_s=args.budget_s,
            model_reply_budget=args.model_reply_budget, max_decisions=None,
            feedback=args.feedback, images=args.images, correction_version=args.correction_version,
            metadata=metadata)
        result["common_context_sha256"] = common_hash
        (root / "prompt_sources.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        robo = host.robot_cls_for(args.task)(backend)
        workspace = root / "workspace"
        workspace.mkdir()
        options = dict(workspace=workspace, feedback=args.feedback, images=args.images, max_turns=None)
        toolkit = (ArmToolkit(robo, arm="cells", **options) if args.interface == "cells"
                   else PrimitiveToolkit(robo, **options))
        result["startup_s"] = time.perf_counter() - started
        _write(root / "initial.json", result)
        result["status"] = "planner_error"
        if transport is None:
            if args.fake:
                transport = fake_transport
            else:
                key = os.environ.get(args.api_key_env)
                if not key:
                    raise RuntimeError(f"credential environment variable is unset: {args.api_key_env}")
                transport = httpx_transport(key)
        # Native cell sandbox uses cwd for relative workspace I/O, as native play does.
        previous_cwd = Path.cwd()
        try:
            os.chdir(workspace)
            result["accounting"] = run_paired_runtime(
                toolkit, prompts[args.interface], list(card.images.values()), interface=args.interface,
                transport=transport, out_dir=runtime_dir, model=args.model,
                model_reply_budget=args.model_reply_budget, budget_s=args.budget_s,
                max_tokens=args.max_tokens, reasoning_effort=args.reasoning, base_url=args.base_url,
                common_context_sha256=common_hash, prompt_metadata=metadata)
        finally:
            os.chdir(previous_cwd)
        result["generation"] = json.loads((runtime_dir / "generation.json").read_text(encoding="utf-8"))
        result["status"] = result["generation"]["status"]
        result["environment_success"] = bool(backend.solved())
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if isinstance(exc, KeyboardInterrupt):
            result["status"] = "interrupted"
    finally:
        protocol_path = runtime_dir / "protocol.json"
        if protocol_path.exists():
            result["protocol"] = json.loads(protocol_path.read_text(encoding="utf-8"))
            result["tool_schema_sha256"] = result["protocol"]["tool_schema_sha256"]
        if toolkit is not None:
            toolkit.robo._ledger.write_jsonl(root / "calls.jsonl")
            # Also preserve partial counts after unexpected runtime exceptions.
            a = result["accounting"]
            a.setdefault("primitive_calls", len(toolkit.robo._ledger))
            a.setdefault("stateful_primitive_calls", toolkit.robo._ledger.stateful_calls())
            a.setdefault("interface_calls_executed", sum(t["tool"] != "finish" for t in toolkit.turns))
            a.setdefault("finish_calls_executed", sum(t["tool"] == "finish" for t in toolkit.turns))
            if not result["generation"]:
                journal = runtime_dir / "responses.jsonl"
                responses = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()] if journal.exists() else []
                result["generation"]["response_models"] = responses
                a.setdefault("http_attempts", len(responses))
                a.setdefault("successful_model_replies", sum(r["valid_reply"] for r in responses))
        if backend is not None:
            result["accounting"]["env_steps"] = backend.env_steps()
            result["environment_success"] = bool(backend.solved())
            with contextlib.suppress(Exception):
                backend.close()
        result["total_wall_s"] = time.perf_counter() - started
        _write(root / "result.json", result)
    return result


def parser():
    from .suite import TASKS
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task", choices=TASKS, required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--trajectory-seed", type=int, default=None)
    p.add_argument("--interface", choices=("cells", "primitive_tools"), required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", default="gpt-6-astra")
    p.add_argument("--model-reply-budget", type=int, choices=(40,), default=40)
    p.add_argument("--budget-s", type=float, default=600)
    p.add_argument("--feedback", choices=("pure",), default="pure")
    p.add_argument("--images", choices=("on-demand",), default="on-demand")
    p.add_argument("--reasoning", choices=("high",), default="high")
    p.add_argument("--max-tokens", type=int, choices=(8192,), default=8192)
    p.add_argument("--base-url", default="http://127.0.0.1:18317/v1")
    p.add_argument("--api-key-env", default="OPENAI_API_KEY")
    p.add_argument("--correction-version", choices=(CORRECTION_VERSION,), default=CORRECTION_VERSION)
    p.add_argument("--fake", action="store_true")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if args.trajectory_seed is None:
        args.trajectory_seed = args.seed
    if args.seed < 0 or args.trajectory_seed < 0 or not math.isfinite(args.budget_s) or args.budget_s <= 0:
        p.error("seeds must be nonnegative and budget_s positive")
    endpoint = urlsplit(args.base_url)
    if endpoint.scheme not in ("http", "https") or not endpoint.hostname or endpoint.username \
            or endpoint.password or endpoint.query or endpoint.fragment:
        p.error("base URL must be an HTTP endpoint without credentials, query or fragment")
    result = run_episode(args)
    print(json.dumps({k: result[k] for k in ("task", "seed", "interface", "fake", "status", "environment_success")}))
    return 0 if result["status"] in ("completed", "timeout", "malformed") else 2


if __name__ == "__main__":
    raise SystemExit(main())
