"""Execute one validated candidate through the unchanged native cell runtime.

No optimizer/model client is provided. CLI validation is the default; --run is
required for execution. A production suite must supply an outer process watchdog
because the native timer cannot interrupt arbitrary Python compute or sleep.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import time

from .candidate import STATIC_CHECK_VERSION, validate_candidate, candidate_responses, verify_source_parent
from .identity import digest, verify_implementation
from repro.offline.bundle import read, verify_runtime, write_new
from repro.offline.runtime import RecordedTransport

OFFLINE_BUDGET_S = 120
STATIC_LIMITATION = (
    "Compile, native audit_source and additional AST checks are conservative static checks, "
    "not a complete security proof or an operating-system sandbox."
)


def prepare(candidate, bundle, seed, *, ancestors=None, expected_implementation=None):
    """Validate without creating files, booting a simulator or contacting a model."""
    if type(seed) is not int or not 0 <= seed < 40:
        raise ValueError("only integer development seeds 0-39 are permitted")
    verify_runtime(bundle)
    candidate = validate_candidate(candidate)
    if ancestors is None:
        ancestors = []
    if type(ancestors) is not list:
        raise ValueError("ancestors must be a JSON list ordered from direct parent toward P0")
    ancestors = [validate_candidate(parent) for parent in ancestors]
    verify_source_parent(candidate, bundle, ancestors=ancestors)
    implementation = verify_implementation(expected_implementation)
    responses = candidate_responses(candidate)
    return candidate, implementation, responses, ancestors


def execute(candidate, bundle, seed: int, out: Path, *, ancestors=None, expected_implementation=None):
    """Run a NEW candidate; never convert or execute P0 through this function.

    The caller must isolate each episode in a process and impose a hard outer
    deadline. This function intentionally does not implement a repair search.
    """
    candidate, implementation, responses, ancestors = prepare(candidate, bundle, seed,
        ancestors=ancestors, expected_implementation=expected_implementation)
    task = candidate["task"]
    source = bundle["policies"][task]
    execution = source["execution"]
    lineage = {"schema": "pyrua-surrol-repair-lineage-v1", "candidate_sha256": candidate["candidate_sha256"],
        "source_bundle_sha256": bundle["bundle_sha256"], "root_policy_sha256": digest(source),
        "ancestors": ancestors, "order": "direct_parent_toward_P0",
        "parent_representation": "candidate_policy" if ancestors else "unchanged_source_policy_object",
        "acceptance_note": "Lineage identity only; no claim that any parent was accepted by a development gate."}
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if {path.name for path in out.iterdir()} - {"process.json", "process.log"}:
        raise FileExistsError("refusing to replace an existing candidate attempt")

    # An exclusive claim closes concurrent first-attempt races. Interrupted
    # attempts are retained for a future suite to classify as unknown.
    write_new(out / "attempt.json", {"candidate_sha256": candidate["candidate_sha256"],
        "source_bundle_sha256": bundle["bundle_sha256"], "seed": seed,
        "implementation_sha256": digest(implementation)})
    write_new(out / "candidate.json", candidate)
    write_new(out / "lineage.json", lineage)
    write_new(out / "implementation.json", implementation)
    write_new(out / "candidate_responses.json", responses)
    validation = {"schema": "pyrua-surrol-repair-static-check-v1", "checker_version": STATIC_CHECK_VERSION,
                  "compile_passed": True,
                  "native_audit_flags": [], "candidate_checks_passed": True,
                  "limitations": STATIC_LIMITATION}
    write_new(out / "validation.json", validation)
    protocol = {"schema": "pyrua-surrol-repair-protocol-v1", "task": task, "seed": seed,
        "candidate_sha256": candidate["candidate_sha256"],
        "source_bundle_sha256": bundle["bundle_sha256"],
        "parent_policy_sha256": candidate["parent_policy_sha256"],
        "parent_representation": lineage["parent_representation"], "lineage_sha256": digest(lineage),
        "response_sequence_sha256": digest(responses),
        "transport": "in_memory_recorded_responses", "model": "IN_MEMORY_RECORDED_RESPONSES", "retries": 0,
        "offline_budget_s": OFFLINE_BUDGET_S, "source_online_budget_s": execution["online_budget_s"],
        "max_episode_steps": execution["max_episode_steps"], "max_turns": None, "max_tokens": 8192,
        "feedback": execution["feedback"], "images": execution["images"],
        "tool_choice": execution["tool_choice"], "nudges": execution["nudges"],
        "implementation_sha256": digest(implementation), "requires_external_process_watchdog": True}
    write_new(out / "protocol.json", protocol)
    started = time.perf_counter()
    result = {"schema": "pyrua-surrol-repair-episode-v1", "task": task, "seed": seed,
        "split": "development", "development_stratum": "seen_source_seed" if seed == 0 else "other_development_seed",
        "candidate_sha256": candidate["candidate_sha256"],
        "source_bundle_sha256": bundle["bundle_sha256"], "parent_policy_sha256": candidate["parent_policy_sha256"],
        "lineage_sha256": digest(lineage), "parent_representation": lineage["parent_representation"],
        "source_cell_id": source["source_cell_id"], "response_sequence_sha256": digest(responses),
        "implementation_sha256": digest(implementation), "source_development_cost_ref": "bundle.source_development_cost",
        "candidate_generation_cost": None, "candidate_generation_cost_note": "Not measured by this executor; attach generator provenance separately.",
        "evaluation_model_calls": 0, "evaluation_tokens": 0, "network_requests": 0,
        "offline_budget_s": OFFLINE_BUDGET_S, "max_episode_steps": execution["max_episode_steps"],
        "env_steps": None, "status": "boot_error", "environment_success": None,
        "error": None, "finish": None, "native_dispatch": None, "protocol": protocol,
        "validation": validation,
        "notes": ["This artifact is a new candidate, not the original P0 policy or an offline source bundle.",
                  "P0 remains its complete, unchanged assistant sequence; no P0 normalization is performed.",
                  "The fixed response sequence ignores planner feedback; candidate Python code can read current public observations.",
                  "Offline wall time is independent of source online timing; a separate process watchdog is required.",
                  "Only the current native backend predicate determines success, never finish status or summary.",
                  "Zero HTTP is an implementation/log consistency claim, not an independent packet capture.", STATIC_LIMITATION]}
    backend = toolkit = None
    transport = RecordedTransport(responses, journal=out / "dispatch.jsonl")
    try:
        from pyrualean.arms import ArmToolkit
        from pyrualean.hosts import surrol_native as host
        from pyrualean.openai_runtime import run_openai_agent
        from repro.paired.scene import capture_initial_state, pinned_rng

        cell = host.Cell(task=task, seed=seed, max_episode_steps=execution["max_episode_steps"]).with_budget()
        if cell.budget != execution["max_episode_steps"]:
            raise ValueError("native evaluator horizon differs from the source")
        with pinned_rng(seed) if task == "ActiveTrack" else contextlib.nullcontext():
            backend, _ = host.boot(cell, out)
        card = host.dump_card(backend, cell, out)
        initial = capture_initial_state(backend, task=task, seed=seed, trajectory_seed=seed,
                                       images=card.images, out_dir=out / "host_diagnostics")
        result.update(initial)
        if seed == 0:
            for key in ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images"):
                if initial[key] != source["source_pair_evidence"][key]:
                    raise ValueError(f"seed-0 candidate initial state differs from the source: {key}")
        workspace = out / "workspace"
        workspace.mkdir()
        robo = host.robot_cls_for(task)(backend)
        toolkit = ArmToolkit(robo, arm="cells", workspace=workspace, max_turns=None,
                             feedback=protocol["feedback"], images=protocol["images"])
        result["startup_s"] = time.perf_counter() - started
        result["status"] = "execution_error"
        prompt = card.render()
        result["runtime_prompt_sha256"] = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        write_new(out / "initial.json", result)
        with (out / "replay_prompt.txt").open("x", encoding="utf-8") as handle:
            handle.write(prompt)
        previous = Path.cwd()
        try:
            os.chdir(workspace)
            generation = run_openai_agent(prompt, list(card.images.values()), toolkit,
                model=protocol["model"], base_url="http://unused.invalid/v1", api_key=None,
                max_turns=None, budget_s=OFFLINE_BUDGET_S, out_dir=out / "native_replay", arm="cells",
                max_tokens=8192, tool_choice=protocol["tool_choice"], nudges=protocol["nudges"], retries=0,
                transport=transport, should_stop=transport.exhausted, on_timeout=lambda: robo._stop_episode("timeout"))
        finally:
            os.chdir(previous)
        events = out / "native_replay/openai_events.jsonl"
        if not events.exists():
            events.open("x", encoding="utf-8").close()
        write_new(out / "native_replay/generation.json", generation)
        result.update(status=generation["status"], native_dispatch=generation, finish=toolkit.finish)
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if isinstance(exc, KeyboardInterrupt):
            result["status"] = "interrupted"
    finally:
        result["recorded_responses_consumed"] = transport.consumed
        result["recorded_responses_available"] = len(responses)
        if toolkit is not None:
            result["primitive_calls"] = len(toolkit.robo._ledger)
            result["stateful_primitive_calls"] = toolkit.robo._ledger.stateful_calls()
            result["interface_calls_executed"] = sum(turn["tool"] != "finish" for turn in toolkit.turns)
            result["finish_calls_executed"] = sum(turn["tool"] == "finish" for turn in toolkit.turns)
            toolkit.robo._ledger.write_jsonl(out / "calls.jsonl")
            write_new(out / "tool_turns.json", toolkit.turns)
        if backend is not None:
            result["env_steps"] = backend.env_steps()
            result["environment_success"] = bool(backend.solved())
            with contextlib.suppress(Exception):
                backend.close()
        result["wall_s"] = time.perf_counter() - started
        write_new(out / "result.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--ancestors", type=Path, help="JSON list of full candidates, direct parent first, ending at a P0 child")
    parser.add_argument("--expected-implementation", type=Path, help="Frozen implementation JSON supplied by a future suite")
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--run", action="store_true", help="Execute; caller must provide a process watchdog")
    args = parser.parse_args(argv)
    candidate, bundle = read(args.candidate), read(args.bundle)
    ancestors = read(args.ancestors) if args.ancestors else []
    expected_implementation = read(args.expected_implementation) if args.expected_implementation else None
    if not args.run:
        checked, implementation, responses, checked_ancestors = prepare(candidate, bundle, args.seed,
            ancestors=ancestors, expected_implementation=expected_implementation)
        print(json.dumps({"validated_only": True, "candidate_sha256": checked["candidate_sha256"],
                          "implementation_sha256": digest(implementation), "responses": len(responses),
                          "ancestors": len(checked_ancestors)}))
        return 0
    if args.out is None:
        parser.error("--run requires --out")
    result = execute(candidate, bundle, args.seed, args.out, ancestors=ancestors,
                     expected_implementation=expected_implementation)
    print(json.dumps({key: result[key] for key in ("task", "seed", "status", "environment_success")}))
    return 0 if result["status"] in ("completed", "timeout", "malformed") else 2


if __name__ == "__main__":
    raise SystemExit(main())
