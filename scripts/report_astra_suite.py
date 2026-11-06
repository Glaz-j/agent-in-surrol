"""Independently audit a frozen 10-task, 10-seed Astra suite without changing it.

Default invocation refuses incomplete or invalid evidence. Use --allow-partial
only for a clearly labelled diagnostic snapshot. Outputs must be outside the
run directory. No simulator, model, or repository runner is imported.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any

TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve", "PegTransfer",
         "NeedleRegrasp", "BiPegTransfer", "ECMReach", "MisOrient", "StaticTrack", "ActiveTrack")
IDENTITY_KEYS = ("schema", "config", "cells", "source", "python")
TOKEN_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens",
              "reasoning_output_tokens", "total_tokens")
INFRA_STATUSES = {"boot_error", "planner_error", "error"}
POLICY_STATUSES = {"completed", "call_budget", "timeout", "malformed"}


class AuditError(ValueError):
    """Evidence is incomplete, inconsistent, or outside this report's scope."""


def _number(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read(path: Path, evidence: dict[str, Any], root: Path, *, lines=False) -> Any:
    raw = path.read_bytes()
    evidence[path.relative_to(root).as_posix()] = {"sha256": _sha(raw), "bytes": len(raw)}
    text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode("utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()] if lines else json.loads(text)


def _manifest(root: Path, expected_model: str) -> tuple[dict, dict]:
    evidence: dict[str, Any] = {}
    manifest = _read(root / "manifest.json", evidence, root)
    if not isinstance(manifest, dict) or manifest.get("schema") != "pyrua-surrol-suite-v1":
        raise AuditError("unsupported manifest schema")
    identity = {key: manifest.get(key) for key in IDENTITY_KEYS}
    if _sha(json.dumps(identity, sort_keys=True).encode()) != manifest.get("manifest_sha256"):
        raise AuditError("manifest checksum mismatch")
    cells, config = manifest.get("cells"), manifest.get("config")
    if not isinstance(cells, list) or len(cells) != 100 or not isinstance(config, dict):
        raise AuditError("expected a frozen plan of exactly 100 cells")
    pairs = []
    for cell in cells:
        if not isinstance(cell, dict) or cell.get("task") not in TASKS or type(cell.get("seed")) is not int:
            raise AuditError("invalid planned task/seed")
        if not _number(cell.get("budget_s")) or cell["budget_s"] <= 0:
            raise AuditError("invalid planned time budget")
        configured_budget = config.get("budget_s")
        if cell["task"] in {"NeedleRegrasp", "BiPegTransfer"} and config.get("bimanual_budget_s") is not None:
            configured_budget = config["bimanual_budget_s"]
        if not _number(configured_budget) or configured_budget <= 0 or cell["budget_s"] != configured_budget:
            raise AuditError("cell budget contradicts manifest configuration")
        pairs.append((cell["task"], cell["seed"]))
    if len(set(pairs)) != 100 or set(pairs) != {(t, s) for t in TASKS for s in range(10)}:
        raise AuditError("plan must contain each of the 10 tasks and seeds 0-9 exactly once")
    if config.get("model") != expected_model or config.get("runtime") != "openai":
        raise AuditError("manifest model/runtime differs from the requested Astra audit")
    if not isinstance(config.get("tag"), str) or not re.fullmatch(r"[A-Za-z0-9_.-]*", config["tag"]):
        raise AuditError("unsafe or missing directory tag")
    required = ("arm", "feedback", "images", "reasoning", "max_turns", "primitives",
                "max_programs", "base_url", "openai_max_tokens", "openai_nudges",
                "openai_timeout_s", "openai_extra_body", "openai_tool_choice", "openai_temperature")
    if any(key not in config for key in required):
        raise AuditError("manifest is missing protocol settings")
    return manifest, evidence


def _expect(actual: Any, expected: Any, label: str, errors: list[str]) -> None:
    # bool is an int subclass; do not accept True as a seed, count, or budget.
    if (actual != expected or (type(expected) is int and type(actual) is not int)
            or ((type(actual) is bool) != (type(expected) is bool))):
        errors.append(f"{label} mismatch")


def tracking_quality(calls: list[dict], episode_steps: Any, horizon: int = 500) -> dict:
    """Recover only the tracking statistics supported by the raw ledger.

    Pinned SurRoL adapter _track appends an error before each _step. It stores
    rounded mean/worst and steps_used, NOT len(errors). Cancellation can happen
    between append and _step; zero-step calls use [start_px] as a fallback.
    Therefore steps_used is coverage, not an invented sample_count weight.
    """
    records = []
    issues = []
    for call in calls:
        if call.get("tool") != "track":
            continue
        summary = call.get("summary") or {}
        kwargs = call.get("kwargs") or {}
        target = kwargs.get("target_ndc")
        if target is None:
            target = [0.0, 0.0]
        centered = isinstance(target, (list, tuple)) and len(target) == 2 and target == [0, 0]
        steps, used = call.get("env_steps"), summary.get("steps_used")
        valid_steps = type(steps) is int and steps >= 0 and type(used) is int and used == steps
        mean, worst, count = summary.get("mean_px"), summary.get("worst_px"), summary.get("sample_count")
        valid_metrics = call.get("ok") is True and _number(mean) and _number(worst) and worst >= mean
        valid_count = type(count) is int and count > 0
        row = {"ledger_index": call.get("index"), "call_ok": call.get("ok"),
               "env_steps": steps, "reported_steps_used": used,
               "mean_px": mean, "worst_px": worst,
               "sample_count": count if valid_count else None,
               "sample_count_source": "recorded_summary" if valid_count else "not_recorded",
               "requested_target_ndc": target, "target_is_image_center": centered,
               "metric": "pre_step_distance_to_requested_target_px",
               "coverage_steps_valid": valid_steps,
               "metrics_valid": valid_metrics,
               "zero_step_fallback": valid_steps and steps == 0,
               "step_end": summary.get("step"),
               "lost": summary.get("lost"), "truncated": summary.get("truncated")}
        records.append(row)
        if not valid_steps:
            issues.append(f"track call {call.get('index')} has inconsistent/missing step coverage")
        if not valid_metrics:
            issues.append(f"track call {call.get('index')} has missing/invalid pixel metrics")
    positive = [r for r in records if r["coverage_steps_valid"] and r["env_steps"] > 0]
    covered = sum(r["env_steps"] for r in positive)
    episode_known = type(episode_steps) is int and episode_steps >= 0
    if episode_known and covered > episode_steps:
        issues.append("track coverage exceeds episode environment steps")
    complete_coverage = episode_known and episode_steps == horizon and covered == horizon and not issues
    quality = {"horizon": horizon, "episode_env_steps": episode_steps,
               "track_covered_env_steps": covered,
               "uncovered_env_steps": episode_steps - covered if episode_known and covered <= episode_steps else None,
               "recorded_sample_count": sum(r["sample_count"] for r in positive) if positive and all(r["sample_count"] is not None for r in positive) else None,
               "whole_episode_mean_px": None, "whole_episode_worst_px": None,
               "whole_call_mean_px": None, "whole_call_worst_px": None,
               "status": "partial_or_unrecoverable" if records else "no_track_measurements",
               "calls": records, "issues": issues,
               "sampling_note": "Pre-step errors, relative to requested target_ndc; post-final-step error is excluded. Current adapter does not record actual sample_count. Zero-step fallback means are excluded."}
    if complete_coverage and len(positive) == 1 and positive[0]["metrics_valid"]:
        sole = positive[0]
        quality["whole_call_mean_px"] = sole["mean_px"]
        quality["whole_call_worst_px"] = sole["worst_px"]
        quality["status"] = "whole_horizon_single_track_call"
        if sole["target_is_image_center"]:
            quality["whole_episode_mean_px"] = sole["mean_px"]
            quality["whole_episode_worst_px"] = sole["worst_px"]
        else:
            quality["issues"].append("requested target is not image center; whole-call metric is not center tracking error")
    elif complete_coverage and positive and all(r["metrics_valid"] and r["sample_count"] is not None and r["target_is_image_center"] for r in positive):
        samples = sum(r["sample_count"] for r in positive)
        quality["whole_episode_mean_px"] = sum(r["mean_px"] * r["sample_count"] for r in positive) / samples
        quality["whole_episode_worst_px"] = max(r["worst_px"] for r in positive)
        quality["status"] = "whole_horizon_weighted_recorded_samples"
        quality["aggregation_note"] = "Weighted by actual recorded sample_count; input per-call means are rounded to 0.001 px."
    elif complete_coverage and len(positive) > 1:
        quality["issues"].append("full step coverage does not supply missing actual sample counts; no whole-episode mean reconstructed")
    elif covered < horizon:
        quality["issues"].append("track summaries do not cover the full 500-step horizon")
    return quality


def _cell(root: Path, cell: dict, manifest: dict) -> dict:
    config = manifest["config"]
    name = f"{cell['task']}_s{cell['seed']}{config['tag']}"
    folder = root / name
    row = {"task": cell["task"], "seed": cell["seed"], "directory": name,
           "metric": "survival_500_steps" if cell["task"] == "ActiveTrack" else "goal_success",
           "planned_budget_s": cell["budget_s"], "category": "pending", "terminal": False,
           "environment_success": None, "errors": [], "warnings": [], "evidence": {}}
    errors, evidence = row["errors"], row["evidence"]
    if not (folder / "suite-execution.json").exists():
        if (folder / "result.json").exists():
            row["warnings"].append("result exists without terminal execution record; not counted")
        return row
    row["terminal"] = True
    row["category"] = "infrastructure_error"
    try:
        execution = _read(folder / "suite-execution.json", evidence, root)
        if not isinstance(execution, dict):
            raise AuditError("execution record is not an object")
        _expect(execution.get("manifest_sha256"), manifest["manifest_sha256"], "execution manifest", errors)
        terminal, code = execution.get("terminal"), execution.get("exit_code")
        if terminal not in {"exited", "outer_timeout", "launch_error"}:
            errors.append("unknown execution terminal state")
        if (terminal == "outer_timeout" and code is not None or
                terminal == "launch_error" and code != -1 or
                terminal == "exited" and (type(code) is not int or code == -1)):
            errors.append("terminal state and exit code disagree")
        if not _number(execution.get("wall_s")):
            errors.append("invalid execution wall time")
        row.update(execution_status=terminal, exit_code=code, wall_s=execution.get("wall_s"))
        log = root / (name + ".log")
        if log.exists():
            raw = log.read_bytes()
            evidence[log.relative_to(root).as_posix()] = {"sha256": _sha(raw), "bytes": len(raw)}
        if not (folder / "result.json").exists():
            if terminal == "exited" and code == 0:
                errors.append("zero exit without result")
            row["warnings"].append("terminal attempt has no result; outcome unknown and denominator retained")
            return row
        result = _read(folder / "result.json", evidence, root)
        if not isinstance(result, dict):
            raise AuditError("result is not an object")
        generation, host = result.get("generation") or {}, result.get("host") or {}
        if not isinstance(generation, dict) or not isinstance(host, dict):
            raise AuditError("generation/host must be objects")
        expected = {"schema": "pyrualean-episode-v2", "task": cell["task"], "seed": cell["seed"],
                    "model": config["model"], "arm": config["arm"], "feedback": config["feedback"],
                    "images": config["images"], "max_turns": config["max_turns"],
                    "timeout_s": cell["budget_s"], "reasoning_effort": config["reasoning"],
                    "max_programs": config["max_programs"]}
        for key, value in expected.items():
            _expect(result.get(key), value, key, errors)
        for key, value in {"runtime": config["runtime"], "primitive_set": config["primitives"],
                           "base_url": config["base_url"]}.items():
            _expect(host.get(key), value, "host." + key, errors)
        success, status = result.get("environment_success"), result.get("status")
        if type(success) is not bool:
            errors.append("environment_success must be a JSON boolean")
        if status not in INFRA_STATUSES | POLICY_STATUSES:
            errors.append("unknown result status")
        if status in POLICY_STATUSES:
            for field in ("calls", "stateful_calls", "tool_turns", "env_steps", "env_steps_total"):
                if type(result.get(field)) is not int or result[field] < 0:
                    errors.append("invalid integer counter " + field)
        if cell["task"] == "ActiveTrack":
            _expect(result.get("max_episode_steps"), 500, "ActiveTrack horizon", errors)
            if success is True and (not _number(result.get("env_steps_total")) or result["env_steps_total"] < 500):
                errors.append("ActiveTrack survival requires a completed 500-step horizon")
        row.update(result_status=status, recorded_environment_success=success,
                   finish=result.get("finish"), env_steps=result.get("env_steps"),
                   calls=result.get("calls"), stateful_calls=result.get("stateful_calls"),
                   tool_turns=result.get("tool_turns"), generation_status=generation.get("status"),
                   policy_wall_s=result.get("policy_wall_s"), total_wall_s=result.get("total_wall_s"),
                   generation_elapsed_s=generation.get("elapsed_s"),
                   generation_errors_count=len(generation.get("errors") or []))
        infra = (terminal != "exited" or code != 0 or status in INFRA_STATUSES
                 or (generation.get("status") == "error" and success is not True))
        if generation.get("status") == "error" and success is True:
            row["warnings"].append("provider error after recorded environment success; outcome retained, provider error reported separately")
        if success is True and (status in INFRA_STATUSES or terminal != "exited" or code != 0):
            errors.append("environment success contradicts infrastructure terminal state")
        if status in POLICY_STATUSES or generation.get("options"):
            for key, value in {"runtime": config["runtime"], "model": config["model"],
                               "base_url": config["base_url"]}.items():
                _expect(generation.get(key), value, "generation." + key, errors)
            _expect(generation.get("models"), [config["model"]], "generation.models", errors)
            options = generation.get("options") or {}
            expected_options = {"model": config["model"], "max_turns": config["max_turns"],
                                "max_tokens": config["openai_max_tokens"],
                                "temperature": config["openai_temperature"],
                                "extra_body": config["openai_extra_body"],
                                "tool_choice": config["openai_tool_choice"],
                                "nudges": config["openai_nudges"],
                                "request_timeout_s": config["openai_timeout_s"]}
            for key, value in expected_options.items():
                _expect(options.get(key), value, "generation.options." + key, errors)
        for key in TOKEN_KEYS:
            value = generation.get(key)
            if value is not None and (type(value) is not int or value < 0):
                errors.append(f"invalid {key}")
            row[key] = value if type(value) is int and value >= 0 else None
        if all(row[k] is not None for k in ("input_tokens", "output_tokens", "total_tokens")):
            if row["total_tokens"] != row["input_tokens"] + row["output_tokens"]:
                errors.append("token total disagrees with input + output")
        for field in ("policy_wall_s", "total_wall_s", "generation_elapsed_s"):
            if row[field] is not None and not _number(row[field]):
                errors.append("invalid " + field)
        # Failed boot/launch attempts may legitimately have no runtime artifacts.
        artifacts_required = not infra
        calls = messages = turns = events = None
        for filename, kind in (("calls.jsonl", "calls"), ("messages.json", "messages"),
                               ("tool_turns.json", "turns")):
            path = folder / filename
            if not path.exists():
                if artifacts_required:
                    errors.append("missing " + filename)
                continue
            value = _read(path, evidence, root, lines=filename.endswith("jsonl"))
            if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
                raise AuditError(filename + " must contain object records")
            if kind == "calls": calls = value
            elif kind == "messages": messages = value
            else: turns = value
        event_path = folder / "openai_events.jsonl"
        if not event_path.exists(): event_path = folder / "openai_events.jsonl.gz"
        if event_path.exists():
            events = _read(event_path, evidence, root, lines=True)
            if any(not isinstance(x, dict) for x in events):
                raise AuditError("events must contain object records")
        elif artifacts_required:
            errors.append("missing runtime event transcript")
        prompt = folder / "prompt.txt"
        if prompt.exists():
            raw = prompt.read_bytes()
            evidence[prompt.relative_to(root).as_posix()] = {"sha256": _sha(raw), "bytes": len(raw)}
            expected_hash = (result.get("prompt") or {}).get("sha256")
            if expected_hash and _sha(raw) != expected_hash:
                errors.append("prompt checksum mismatch")
        if calls is not None:
            _expect(len(calls), result.get("calls"), "ledger call count", errors)
            _expect([c.get("index") for c in calls], list(range(len(calls))), "ledger indices", errors)
            _expect(sum(c.get("stateful") is True for c in calls), result.get("stateful_calls"), "stateful count", errors)
            if any(type(c.get("stateful")) is not bool for c in calls):
                errors.append("ledger stateful must be boolean")
            if any(c.get("env_steps") is not None and (type(c["env_steps"]) is not int or c["env_steps"] < 0) for c in calls):
                errors.append("invalid ledger environment steps")
            else:
                _expect(sum(c.get("env_steps") or 0 for c in calls), result.get("env_steps"), "ledger environment steps", errors)
            row["call_errors"] = sum(c.get("ok") is False for c in calls)
            if cell["task"] == "ActiveTrack":
                row["tracking_quality"] = tracking_quality(calls, result.get("env_steps_total"))
        if turns is not None:
            _expect(len(turns), result.get("tool_turns"), "tool turn count", errors)
        if messages is not None:
            _expect(len(messages), generation.get("messages"), "transcript message count", errors)
            if not messages or messages[0].get("role") != "user":
                errors.append("missing initial user prompt in transcript")
            ids, replies = [], []
            for message in messages:
                if message.get("role") not in {"user", "assistant", "tool", "system"}:
                    errors.append("invalid transcript role")
                if message.get("role") == "assistant":
                    for call in message.get("tool_calls") or []:
                        if not isinstance(call, dict) or call.get("type") != "function" or not isinstance(call.get("function"), dict):
                            raise AuditError("invalid chat-completions tool call transcript")
                        ids.append(call.get("id"))
                if message.get("role") == "tool": replies.append(message.get("tool_call_id"))
            if len(set(ids)) != len(ids) or any(not isinstance(i, str) for i in ids) or any(i not in ids for i in replies):
                errors.append("transcript tool-call IDs are inconsistent")
            if len(replies) != len(set(replies)):
                errors.append("duplicate tool replies")
            if not infra and set(ids) != set(replies):
                errors.append("unanswered tool calls in terminal transcript")
            if generation.get("tool_calls") is not None:
                names = Counter(call["function"].get("name") for m in messages if m.get("role") == "assistant"
                                for call in m.get("tool_calls") or [])
                _expect(dict(names), generation["tool_calls"], "transcript tool name counts", errors)
        if events is not None:
            requests = [e for e in events if e.get("type") == "request"]
            _expect(len(requests), generation.get("requests"), "event request count", errors)
            usages = [e.get("usage") for e in events if e.get("type") == "assistant"]
            if messages is not None:
                _expect(len(usages), sum(m.get("role") == "assistant" for m in messages), "assistant event count", errors)
            if usages and all(isinstance(u, dict) for u in usages):
                for field, usage_key in (("input_tokens", "prompt"), ("output_tokens", "completion"),
                                         ("cached_input_tokens", "cached"), ("reasoning_output_tokens", "reasoning")):
                    if all(type(u.get(usage_key)) is int for u in usages):
                        _expect(sum(u[usage_key] for u in usages), row[field], "event " + field, errors)
            row["http_failures"] = sum(e.get("ok") is False for e in requests)
        if not errors and not infra:
            row["environment_success"] = success
            row["category"] = "success" if success else "policy_failure"
        return row
    except (OSError, ValueError, TypeError, KeyError, AttributeError, EOFError) as exc:
        errors.append(f"artifact read/validation failed: {type(exc).__name__}: {exc}")
        return row


def _aggregate(rows: list[dict]) -> dict:
    categories = Counter(r["category"] for r in rows)
    result = {"planned": len(rows), "terminal_attempts": sum(r["terminal"] for r in rows),
              "completed_valid_outcomes": categories["success"] + categories["policy_failure"],
              "successes": categories["success"], "policy_failures": categories["policy_failure"],
              "infrastructure_errors": categories["infrastructure_error"], "pending": categories["pending"],
              "provider_error_cells": sum(r.get("generation_status") == "error" or bool(r.get("generation_errors_count")) for r in rows),
              "timeouts": sum(r.get("result_status") == "timeout" or r.get("execution_status") == "outer_timeout" for r in rows),
              "audit_error_cells": sum(bool(r["errors"]) for r in rows),
              "fixed_denominator_rate": categories["success"] / len(rows) if rows else None}
    for field in (*TOKEN_KEYS, "wall_s", "policy_wall_s", "total_wall_s", "generation_elapsed_s"):
        values = [r[field] for r in rows if r["terminal"] and _number(r.get(field))]
        result[field] = {"sum": sum(values) if values else None, "observed_cells": len(values),
                         "mean_observed": sum(values) / len(values) if values else None}
    return result


def build_report(suite: Path, *, reference: Path | None = None, expected_model="gpt-6-astra",
                 require_final=True) -> dict:
    root = suite.resolve()
    manifest, evidence = _manifest(root, expected_model)
    rows = [_cell(root, cell, manifest) for cell in manifest["cells"]]
    expected_dirs = {row["directory"] for row in rows}
    extras = sorted(p.name for p in root.iterdir() if p.is_dir() and p.name not in expected_dirs and
                    ((p / "result.json").exists() or (p / "suite-execution.json").exists()))
    overall = _aggregate(rows)
    state = "partial" if overall["pending"] else "final"
    if extras or overall["audit_error_cells"]: state = "invalid"
    report = {"schema": "pyrua-surrol-suite-report-v1", "state": state,
              "complete_benchmark": state == "final" and overall["infrastructure_errors"] == 0,
              "generated_at_utc": datetime.now(timezone.utc).isoformat(),
              "suite": str(root), "manifest": manifest, "manifest_evidence": evidence,
              "protocol": {"transport": "OpenAI-compatible Chat Completions",
                           "requested_model": expected_model,
                           "provider_returned_model_verified": False,
                           "note": "The native openai runtime records requested model/options but does not retain each provider response model field. A separate local gateway probe returned gpt-6-astra. This report covers the current SurRoL state-observation extension, including disclosed expert/private hints; it does not cover the original paper's other simulators. RGB-only is a RoboDojo-specific protocol, not a requirement for all PyRUA mechanism reproductions."},
              "overall_mixed_outcome": overall,
              "goal_tasks": _aggregate([r for r in rows if r["task"] != "ActiveTrack"]),
              "active_track_survival": _aggregate([r for r in rows if r["task"] == "ActiveTrack"]),
              "by_task": [{"task": t, "metric": "survival_500_steps" if t == "ActiveTrack" else "goal_success",
                           **_aggregate([r for r in rows if r["task"] == t])} for t in TASKS],
              "unexpected_episode_directories": extras, "cells": rows,
              "caveats": ["Rates use frozen planned denominators, including infrastructure failures and pending cells.",
                          "Partial snapshots are not final benchmark results.",
                          "The 100-cell aggregate mixes 90 goal-success outcomes with 10 ActiveTrack survival outcomes.",
                          "Token/time means use the explicitly reported observation count; missing usage is never zero-filled.",
                          "Wall-time sums are per-attempt compute duration, not elapsed makespan when jobs run concurrently.",
                          "Official oracle is a reference policy, not a mathematical performance upper bound.",
                          "Historical DeepSeek comparisons are confounded by runtime, request protocol, budgets/feedback, and environment differences; no isolated model effect is established.",
                          "ActiveTrack seeds do not identify paired trajectories across independent processes."]}
    track_rows = [r for r in rows if r["task"] == "ActiveTrack"]
    eligible_quality = [r for r in track_rows if not r["errors"] and r.get("tracking_quality", {}).get("whole_episode_mean_px") is not None]
    report["active_track_quality"] = {
        "planned_episodes": 10,
        "episodes_with_ledger_quality": sum("tracking_quality" in r for r in track_rows),
        "episodes_with_full_horizon_center_error": len(eligible_quality),
        "mean_of_eligible_episode_mean_px": sum(r["tracking_quality"]["whole_episode_mean_px"] for r in eligible_quality) / len(eligible_quality) if eligible_quality else None,
        "worst_eligible_episode_px": max(r["tracking_quality"]["whole_episode_worst_px"] for r in eligible_quality) if eligible_quality else None,
        "eligible_seeds": [r["seed"] for r in eligible_quality],
        "note": "Survival and tracking quality are different metrics. Quality aggregates cover only explicitly eligible full-horizon episodes; missing/partial pixel histories are not zero-filled or inferred from survival.",
    }
    if reference is not None:
        raw = reference.read_bytes()
        ref = json.loads(raw)
        expected = {(c["task"], c["seed"]) for c in manifest["cells"]}
        comparisons = {t: {"task": t} for t in TASKS}
        for method in ("oracle", "expert"):
            cells = ref[method]["cells"]
            if len(cells) != 100 or len({(c["task"], c["seed"]) for c in cells}) != 100 or {(c["task"], c["seed"]) for c in cells} != expected:
                raise AuditError("reference cells do not match the frozen 100-cell plan")
            if any(type(c.get("success")) is not bool for c in cells):
                raise AuditError("reference success must be boolean")
            for task in TASKS:
                subset = [c for c in cells if c["task"] == task]
                hits = sum(c["success"] for c in subset)
                comparisons[task][method] = {"successes": hits, "planned": 10, "rate": hits / 10}
        for task_row in report["by_task"]:
            comparisons[task_row["task"]]["astra"] = {"successes": task_row["successes"], "planned": 10,
                                                       "rate": task_row["fixed_denominator_rate"], "metric": task_row["metric"]}
        report["reference"] = {"path": str(reference.resolve()), "sha256": _sha(raw),
                               "environment_evidence": ref.get("environment_evidence"),
                               "by_task": list(comparisons.values())}
    if require_final and state != "final":
        raise AuditError(f"refusing final report: state={state}, pending={overall['pending']}, "
                         f"audit_error_cells={overall['audit_error_cells']}, extra_directories={len(extras)}")
    return report


def markdown(report: dict) -> str:
    total = report["overall_mixed_outcome"]
    title = "Final audited report" if report["state"] == "final" else "DIAGNOSTIC SNAPSHOT — NOT A FINAL BENCHMARK"
    lines = [f"# Astra SurRoL: {title}", "", f"Audit state: **{report['state']}**. "
             f"Terminal attempts {total['terminal_attempts']}/100; valid outcomes {total['completed_valid_outcomes']}/100; "
             f"infrastructure errors {total['infrastructure_errors']}; provider-error cells {total['provider_error_cells']}; "
             f"pending {total['pending']}.", "",
             f"Frozen manifest: `{report['manifest']['manifest_sha256']}`.", "",
             "| Task | Outcome | Success / planned | Rate | Policy failures | Infra | Pending |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for row in report["by_task"]:
        lines.append(f"| {row['task']} | {row['metric']} | {row['successes']}/{row['planned']} | "
                     f"{row['fixed_denominator_rate']:.1%} | {row['policy_failures']} | {row['infrastructure_errors']} | {row['pending']} |")
    lines.extend(["", f"Goal tasks: {report['goal_tasks']['successes']}/90. "
                  f"ActiveTrack survival: {report['active_track_survival']['successes']}/10. "
                  f"Mixed outcome total: {total['successes']}/100.", "", "| Usage / time | Observed sum | Observed cells / 100 | Mean observed |",
                  "|---|---:|---:|---:|"])
    for field in (*TOKEN_KEYS, "wall_s", "policy_wall_s", "total_wall_s", "generation_elapsed_s"):
        stat = total[field]
        mean = f"{stat['mean_observed']:.2f}" if stat["mean_observed"] is not None else "unknown"
        lines.append(f"| {field} | {stat['sum'] if stat['sum'] is not None else 'unknown'} | {stat['observed_cells']}/100 | {mean} |")
    if "reference" in report:
        lines.extend(["", "| Task | Astra / 10 | Oracle reference / 10 | Handwritten expert / 10 |", "|---|---:|---:|---:|"])
        for row in report["reference"]["by_task"]:
            lines.append(f"| {row['task']} | {row['astra']['successes']} | {row['oracle']['successes']} | {row['expert']['successes']} |")
    quality_summary = report["active_track_quality"]
    lines.extend(["", "ActiveTrack tracking quality (separate from survival):", "",
                  f"Full-horizon center-error metrics available for {quality_summary['episodes_with_full_horizon_center_error']}/10 planned episodes. "
                  f"Mean of those episode means: {quality_summary['mean_of_eligible_episode_mean_px']} px; "
                  f"worst recorded error among them: {quality_summary['worst_eligible_episode_px']} px.", "",
                  "| Seed | Track coverage / episode steps | Actual sample count | Whole-episode mean px | Whole-episode worst px | Quality status |",
                  "|---|---:|---:|---:|---:|---|"])
    for row in report["cells"]:
        if row["task"] != "ActiveTrack":
            continue
        quality = row.get("tracking_quality") or {}
        lines.append(f"| {row['seed']} | {quality.get('track_covered_env_steps', 'unknown')}/{quality.get('episode_env_steps', 'unknown')} | "
                     f"{quality.get('recorded_sample_count') or 'not recorded'} | "
                     f"{quality.get('whole_episode_mean_px') if quality.get('whole_episode_mean_px') is not None else 'unavailable'} | "
                     f"{quality.get('whole_episode_worst_px') if quality.get('whole_episode_worst_px') is not None else 'unavailable'} | "
                     f"{quality.get('status', 'pending or no ledger')} |")
    lines.extend(["", "Each track call's rounded mean/worst, requested target, and step coverage are retained in JSON. "
                  "Only a single call covering the whole 500-step horizon can supply whole-call quality without an explicit sample count; "
                  "multiple calls require recorded sample_count for weighting. Zero-step fallback means are excluded."])
    lines.extend(["", report["protocol"]["note"], ""])
    lines.extend("- " + text for text in report["caveats"])
    issues = [(f"{r['task']} seed {r['seed']}", r["errors"]) for r in report["cells"] if r["errors"]]
    if issues:
        lines.extend(["", "Audit errors:", ""])
        lines.extend(f"- {name}: {'; '.join(errors)}" for name, errors in issues)
    lines.extend(["", "JSON retains the frozen configuration, per-cell categories, usage coverage, and raw-artifact SHA-256 provenance.", ""])
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--expected-model", default="gpt-6-astra")
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.out_dir.resolve().is_relative_to(args.suite.resolve()):
            raise AuditError("report output must be outside the suite; source artifacts are read-only")
        report = build_report(args.suite, reference=args.reference, expected_model=args.expected_model,
                              require_final=not args.allow_partial)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (args.out_dir / "report.md").write_text(markdown(report), encoding="utf-8")
    except (AuditError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Audit refused: {exc}")
        return 2
    print(f"{report['state']}: {args.out_dir / 'report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
