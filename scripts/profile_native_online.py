"""Read-only accounting of sealed native-online confirmation trajectories.

No model, simulator, tokenizer, or frozen runtime module is imported. Byte
composition describes serialized payloads, never token or price attribution.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
TOKEN_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens",
              "reasoning_output_tokens", "total_tokens")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def size(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stats(values):
    values = sorted(x for x in values if x is not None)
    if not values:
        return {"n": 0, "sum": 0, "mean": None, "median": None, "p90": None}
    return {"n": len(values), "sum": sum(values), "mean": statistics.mean(values),
            "median": statistics.median(values),
            "p90": values[max(0, math.ceil(.9 * len(values)) - 1)]}


def token_summary(records):
    answer = {}
    for key in TOKEN_KEYS:
        values = [(r.get("tokens") or {}).get(key) for r in records]
        answer[key] = {"known_sum": sum(v for v in values if v is not None),
                       "unknown_records": sum(v is None for v in values)}
    paired = [(r.get("tokens") or {}) for r in records]
    known = [r["input_tokens"] - r["cached_input_tokens"] for r in paired
             if r.get("input_tokens") is not None and r.get("cached_input_tokens") is not None]
    answer["uncached_input_tokens"] = {"known_sum": sum(known),
                                       "unknown_records": len(records) - len(known)}
    return answer


def code_features(code):
    """Syntactic descriptors only; no claims about semantic necessity or safety."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return {"parseable": False}
    calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == "robo":
                calls.append(node.func.attr)
    return {"parseable": True, "robo_calls": dict(Counter(calls)),
            "has_if": any(isinstance(n, (ast.If, ast.IfExp)) for n in ast.walk(tree)),
            "has_loop": any(isinstance(n, (ast.For, ast.While, ast.AsyncFor)) for n in ast.walk(tree)),
            "has_try": any(isinstance(n, ast.Try) for n in ast.walk(tree)),
            "has_assert": any(isinstance(n, ast.Assert) for n in ast.walk(tree))}


def analyze_episode(case, historical, run_root):
    folder = run_root / case["id"]
    result_path = folder / "result.json"
    require(sha(result_path) == historical["result_sha256"], f"changed result: {case['id']}")
    result = read(result_path)
    for key in ("task", "seed", "condition", "policy"):
        require(result[key] == case[key], f"identity mismatch: {case['id']} {key}")
    require(result["method"] == "online", "not native online")
    seals = result["evidence_sha256"]
    for name, expected in seals.items():
        path = (folder / name).resolve()
        require(path.is_relative_to(folder.resolve()), "out-of-folder evidence")
        require(path.is_file() and sha(path) == expected, f"changed evidence: {case['id']}/{name}")
    accounting = result["accounting"]
    require(accounting["cached_responses_consumed"] == 0, "cached source response used")
    require(accounting["local_retries"] == 0, "injected local retry used")
    records = accounting["model_records"]
    require(len(records) == accounting["model_calls"], "call accounting mismatch")
    require(abs(sum(r["wall_s"] for r in records) - accounting["model_wait_s"]) < 1e-6,
            "model wait mismatch")
    decisions = [json.loads(line) for line in (folder / "arbitration/decisions.jsonl").read_text(encoding="utf-8").splitlines() if line]
    require(len(decisions) == len(records), "decision count mismatch")
    require(all(d["action"] == "model" and d["assessment"]["reason"] == "native_request_passthrough"
                for d in decisions), "non-native decision")
    turns = read(folder / "tool_turns.json")
    ledger = [json.loads(line) for line in (folder / "calls.jsonl").read_text(encoding="utf-8").splitlines() if line]
    rows, cursor, first_messages, preceding = [], 0, None, None
    previous_messages = []
    for index, record in enumerate(records):
        call_dir = folder / "arbitration" / f"model_{index + 1:02d}"
        require(read(call_dir / "record.json") == record, "embedded call record mismatch")
        require(sha(call_dir / "request.body") == record["request_sha256"], "request hash mismatch")
        request = read(call_dir / "request.body")
        messages = request["messages"]
        if first_messages is None:
            first_messages = messages
        prefix_ok = messages[:len(first_messages)] == first_messages
        append_only = messages[:len(previous_messages)] == previous_messages
        additions = messages[len(first_messages):]
        bytes_by_role = Counter()
        for m in additions:
            bytes_by_role[m["role"]] += size(m)
        latest_tools = []
        for m in reversed(messages):
            if m["role"] != "tool":
                break
            latest_tools.append(m)
        feedback_stderr = False
        for m in latest_tools:
            try:
                content = json.loads(m["content"])
                feedback_stderr |= bool(content.get("stderr"))
            except (TypeError, ValueError, AttributeError):
                pass
        row = {"episode": case["id"], "attempt": index + 1, "task": case["task"],
               "group": case["analysis_group"], "status": record["status"],
               "tokens": record.get("tokens"), "wall_s": record["wall_s"],
               "first_call": index == 0, "after_terminal_tool": bool(preceding and preceding["terminated"]),
               "previous_tool_ok": None if preceding is None else preceding["ok"],
               "latest_feedback_has_stderr": feedback_stderr,
               "request_sha256": record["request_sha256"],
               "response_sha256": record.get("response_sha256"),
               "request_bytes": (call_dir / "request.body").stat().st_size,
               "initial_messages_unchanged": prefix_ok, "history_append_only": append_only,
               "initial_messages_bytes": sum(size(m) for m in first_messages),
               "history_message_bytes_by_role": dict(bytes_by_role),
               "tool_schema_bytes": size(request.get("tools", [])),
               "response_tools": [], "code_features": [], "tool_elapsed_s": 0.0,
               "tool_env_steps": 0}
        response_path = call_dir / "response.body"
        if record.get("response_sha256"):
            require(sha(response_path) == record["response_sha256"], "response hash mismatch")
        if record["status"] == "valid_reply":
            response = read(response_path)
            usage = response["usage"]
            require(usage["prompt_tokens"] == record["tokens"]["input_tokens"], "usage mismatch")
            require(usage["completion_tokens"] == record["tokens"]["output_tokens"], "usage mismatch")
            require(usage["total_tokens"] == record["tokens"]["total_tokens"], "usage mismatch")
            require(usage.get("prompt_tokens_details", {}).get("cached_tokens", 0) ==
                    record["tokens"]["cached_input_tokens"], "cached usage mismatch")
            calls = response["choices"][0]["message"].get("tool_calls", [])
            for call in calls:
                function = call["function"]
                name = function["name"]
                row["response_tools"].append(name)
                require(cursor < len(turns) and turns[cursor]["tool"] == name, "tool alignment mismatch")
                preceding = turns[cursor]
                cursor += 1
                row["tool_elapsed_s"] += preceding["elapsed_s"]
                row["tool_env_steps"] += preceding["env_steps"] or 0
                if name == "python":
                    arguments = json.loads(function["arguments"])
                    row["code_features"].append(code_features(arguments["code"]))
            row["phase"] = ("finish_only" if row["response_tools"] == ["finish"] else
                            "initial_generation" if index == 0 else "continuation")
        else:
            row["phase"] = "provider_error"
        rows.append(row)
        previous_messages = messages
    require(cursor == len(turns), "unmatched tool turns")
    expected_usage = historical["request_usage"]
    for key, value in token_summary(records).items():
        if key in expected_usage:
            require(value["known_sum"] == expected_usage[key]["reported_sum"] and
                    value["unknown_records"] == expected_usage[key]["unknown_records"], "historical usage mismatch")
    require(accounting["model_calls"] == historical["model_calls"], "historical calls mismatch")
    process = read(folder / "process.json")
    fault = historical.get("infrastructure_fault")
    episode = {"id": case["id"], "task": case["task"], "seed": case["seed"],
               "condition": case["condition"], "group": case["analysis_group"],
               "status": result["status"], "observed_success": result["success"],
               "infrastructure_fault": fault, "model_calls": len(records),
               "model_wait_s": accounting["model_wait_s"], "startup_s": result.get("startup_s"),
               "execution_s": result.get("execution_s"), "total_wall_s": result["total_wall_s"],
               "process_wall_s": process["wall_s"], "env_steps": result["env_steps"],
               "tool_elapsed_s": sum(t["elapsed_s"] for t in turns),
               "primitive_elapsed_s": sum(x["elapsed_s"] for x in ledger),
               "primitive_calls": len(ledger),
               "public_state_queries": sum(x["tool"] == "view_env_state" for x in ledger),
               "non_stateful_primitives": sum(not x["stateful"] for x in ledger),
               "sealed_files_checked": len(seals), "result_sha256": sha(result_path)}
    return episode, rows


def aggregate(episodes, rows):
    execution = [e for e in episodes if e["execution_s"] is not None]
    phases = {}
    for name in sorted({r["phase"] for r in rows}):
        subset = [r for r in rows if r["phase"] == name]
        phases[name] = {"calls": len(subset), "model_wait_s": stats([r["wall_s"] for r in subset]),
                        "tokens": token_summary(subset)}
    roles = Counter()
    for row in rows:
        roles.update(row["history_message_bytes_by_role"])
    syntaxes = [feature for r in rows for feature in r["code_features"]]
    return {"episodes": len(episodes), "observed_successes": sum(e["observed_success"] for e in episodes),
            "provider_faults": sum(e["status"] == "provider_error" for e in episodes),
            "model_calls": stats([e["model_calls"] for e in episodes]),
            "tokens": token_summary(rows), "phases": phases,
            "calls_after_terminal_tool": sum(r["after_terminal_tool"] for r in rows),
            "calls_after_failed_tool": sum(r["previous_tool_ok"] is False for r in rows),
            "calls_with_latest_stderr": sum(r["latest_feedback_has_stderr"] for r in rows),
            "request_byte_composition": {
                "total_serialized_request_bytes": sum(r["request_bytes"] for r in rows),
                "initial_messages": sum(r["initial_messages_bytes"] for r in rows),
                "tool_schemas": sum(r["tool_schema_bytes"] for r in rows),
                "history_messages_by_role": dict(roles),
                "unchanged_initial_messages_calls": sum(r["initial_messages_unchanged"] for r in rows),
                "append_only_history_calls": sum(r["history_append_only"] for r in rows)},
            "code_syntax": {"cells": len(syntaxes), "parseable": sum(f["parseable"] for f in syntaxes),
                            **{key: sum(f.get(key, False) for f in syntaxes)
                               for key in ("has_if", "has_loop", "has_try", "has_assert")}},
            "timings": {key: stats([e[key] for e in episodes]) for key in
                        ("startup_s", "execution_s", "total_wall_s", "process_wall_s",
                         "model_wait_s", "tool_elapsed_s", "primitive_elapsed_s")},
            "within_episode_model_wait_fraction": stats([e["model_wait_s"] / e["execution_s"]
                                                         for e in execution if e["execution_s"] > 0]),
            "env_steps": sum(e["env_steps"] for e in episodes),
            "public_state_queries": sum(e["public_state_queries"] for e in episodes)}


def render(report):
    lines = ["# Native online PyRUA: sealed-trajectory profile", "",
             "Read-only analysis of 100 normal and 36 stress episodes. No new model calls or simulator rollouts.",
             "All result receipts match the prior final audit; every recorded evidence seal and request/response hash was checked.",
             "This verifies trace identity and accounting, not the correctness of a new method or arbitrary Python transformations.", "",
             "## Cohorts", "",
             "| Group | Episodes | Observed success | Provider faults | Calls | Calls/episode | Known tokens | Unknown usage calls | Cached/input |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, group in report["groups"].items():
        tokens = group["tokens"]
        cached = tokens["cached_input_tokens"]["known_sum"] / tokens["input_tokens"]["known_sum"]
        lines.append(f"| {name} | {group['episodes']} | {group['observed_successes']} | {group['provider_faults']} | {group['model_calls']['sum']} | {group['model_calls']['mean']:.2f} | {tokens['total_tokens']['known_sum']:,} | {tokens['total_tokens']['unknown_records']} | {cached:.1%} |")
    lines += ["", "One stress provider fault has an unknown completed-policy endpoint; its observed backend failure is not an established algorithm failure. The normal provider fault occurred after environment success.",
              "Unknown usage is not zero. Token totals include repeated cached inputs; no dollar cost is inferred.", "", "## Calls by observed response type", "",
              "These labels describe responses, not why a model decision was necessary. Finish is part of the native protocol and is not freely removable.", "",
              "| Group | Response phase | Calls | Model wait total (s) | Known tokens |", "|---|---|---:|---:|---:|"]
    for name, group in report["groups"].items():
        for phase, values in group["phases"].items():
            lines.append(f"| {name} | {phase} | {values['calls']} | {values['model_wait_s']['sum']:.2f} | {values['tokens']['total_tokens']['known_sum']:,} |")
    lines += ["", "## Request byte composition", "",
              "Serialized UTF-8 bytes are not tokens or billed cost. Components omit JSON envelope/separator bytes.", "",
              "| Group | Initial messages | Tool schemas | Assistant history | Tool-result history | Other/envelope |", "|---|---:|---:|---:|---:|---:|"]
    for name, group in report["groups"].items():
        b = group["request_byte_composition"]
        total = b["total_serialized_request_bytes"]
        hist = b["history_messages_by_role"]
        vals = [b["initial_messages"], b["tool_schemas"], hist.get("assistant", 0), hist.get("tool", 0)]
        vals.append(total - sum(vals))
        lines.append(f"| {name} | " + " | ".join(f"{v / total:.1%}" for v in vals) + " |")
    lines += ["", "## Historical timing (not controlled speed comparisons)", "",
              "Model wait is provider roundtrip wall time, not isolated inference time. Process time includes startup and wrapper work. Tool time is the observed cell duration, not real robot duration.", "",
              "| Group | Median process (s) | Median execution (s) | Median model wait (s) | Median tool time (s) | Median per-episode wait/execution |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, g in report["groups"].items():
        t = g["timings"]
        lines.append(f"| {name} | {t['process_wall_s']['median']:.2f} | {t['execution_s']['median']:.2f} | {t['model_wait_s']['median']:.2f} | {t['tool_elapsed_s']['median']:.2f} | {g['within_episode_model_wait_fraction']['median']:.1%} |")
    lines += ["", "## By task", "", "| Group/task | N | Observed success | Calls/episode | Known tokens/episode | State queries |", "|---|---:|---:|---:|---:|---:|"]
    for name, group in report["by_task"].items():
        lines.append(f"| {name} | {group['episodes']} | {group['observed_successes']} | {group['model_calls']['mean']:.2f} | {group['tokens']['total_tokens']['known_sum'] / group['episodes']:.0f} | {group['public_state_queries']} |")
    lines += ["", "ActiveTrack measures fixed-horizon survival and is separate from the nine goal-completion tasks.",
              "The machine-readable profile also separates those panels, records each call's syntax and terminal-state context, and preserves hashes without copying raw prompts or responses.",
              "No semantic call-elimination claim, counterfactual success estimate, causal timing gain, or new performance result follows from this profile.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "runs/confirmation-main-v1-20261112")
    parser.add_argument("--prior-audit", type=Path, default=ROOT / "results/efficiency-recovery-20261112/confirmation-main-final-audit.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest_path = args.run / "manifest.json"
    manifest, audit = read(manifest_path), read(args.prior_audit)
    require(manifest["sha256"] == digest({k: v for k, v in manifest.items() if k != "sha256"})
            == audit["manifest_sha256"], "changed manifest")
    cases = [c for c in manifest["cases"] if c["policy"] == "online"]
    require(Counter(c["analysis_group"] for c in cases) == {"native_normal": 100, "native_stress": 36}, "unexpected cohort")
    require(len({c["id"] for c in cases}) == 136, "duplicate cases")
    historical = {c["id"]: c for c in audit["episodes"]}
    episodes, rows = [], []
    for case in cases:
        episode, calls = analyze_episode(case, historical[case["id"]], args.run)
        episodes.append(episode)
        rows.extend(calls)
    groups, by_task, panels = {}, {}, {}
    for group in sorted({e["group"] for e in episodes}):
        group_e = [e for e in episodes if e["group"] == group]
        group_r = [r for r in rows if r["group"] == group]
        groups[group] = aggregate(group_e, group_r)
        for task in sorted({e["task"] for e in group_e}):
            by_task[f"{group}/{task}"] = aggregate([e for e in group_e if e["task"] == task],
                                                   [r for r in group_r if r["task"] == task])
        for panel, tracking in (("goal_completion", False), ("tracking_survival", True)):
            es = [e for e in group_e if (e["task"] == "ActiveTrack") == tracking]
            if es:
                panels[f"{group}/{panel}"] = aggregate(es, [r for r in group_r if (r["task"] == "ActiveTrack") == tracking])
    report = {"schema": "native-online-profile-v1", "new_model_calls": 0, "new_rollouts": 0,
              "sources": {"manifest_file_sha256": sha(manifest_path), "manifest_content_sha256": manifest["sha256"], "prior_audit_sha256": sha(args.prior_audit),
                          "profiler_sha256": sha(Path(__file__)), "run": args.run.name},
              "verified_episodes": len(episodes), "verified_sealed_files": sum(e["sealed_files_checked"] for e in episodes),
              "verified_call_records": len(rows), "groups": groups, "by_task": by_task,
              "outcome_panels": panels, "episodes": episodes, "calls": rows}
    args.out.mkdir(parents=True, exist_ok=True)
    for name, contents in (("profile.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
                           ("report.md", render(report))):
        path = args.out / name
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(contents)
    print(json.dumps({k: report[k] for k in ("verified_episodes", "verified_sealed_files", "verified_call_records", "new_model_calls", "new_rollouts")}))


if __name__ == "__main__":
    main()
