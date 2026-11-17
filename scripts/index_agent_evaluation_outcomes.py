"""Index stopping conditions and execution errors from sealed formal evidence.

Machine-observable events are not inferred causes. Published manual annotations
are revalidated against sealed evidence; only unreviewed failures remain queued.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.aggregate_agent_evaluation_campaign import aggregate
from scripts.publish_agent_evaluation_cause_review import validate_reviews


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def stopping_condition(row, result, states, card):
    """Classify observable terminal events while retaining independent signals."""
    result, states, card = result or {}, states or [], card or {}
    status, process = row["status"], row["process"]
    horizon = card.get("max_env_steps")
    signals = {
        "native_success": row["native_success"],
        "infrastructure_failure": row["infrastructure_failure"],
        "watchdog_timeout": bool(process.get("timed_out")),
        "nonzero_process_exit": process.get("exit_code") != 0,
        "host_error_type": result.get("host_error_type"),
        "provider_failure": bool(result.get("provider_failed") or row.get("provider_error_records", 0)),
        "agent_timeout": status == "timeout",
        "request_budget_exhausted": status == "request_budget",
        "generation_or_policy_error": status in ("generation_error", "model_protocol_error", "policy_error"),
        "horizon_exhausted": bool(states and horizon is not None and
                                  any(s.get("truncated") and s.get("step", -1) >= horizon for s in states)),
        "tracking_lost": bool(any(s.get("lost") for s in states)),
        "protocol_reports_completed": status == "completed",
        "missing_result": not bool(result),
        "unknown_usage_records": row["usage"]["total_tokens"]["unknown_records"],
    }
    if row["native_success"] is True:
        category = "native_success"
    elif signals["watchdog_timeout"]:
        category = "watchdog_timeout"
    elif signals["provider_failure"]:
        category = "provider_error"
    elif signals["host_error_type"] or signals["nonzero_process_exit"] or signals["missing_result"]:
        category = "host_or_process_error"
    elif signals["agent_timeout"]:
        category = "agent_time_budget"
    elif signals["request_budget_exhausted"]:
        category = "model_request_budget"
    elif signals["generation_or_policy_error"]:
        category = "generation_or_policy_error"
    elif signals["horizon_exhausted"]:
        category = "environment_horizon"
    elif signals["tracking_lost"]:
        category = "tracking_lost"
    elif row["native_success"] is False:
        category = "task_incomplete_at_return"
    else:
        category = "unknown_native_verdict"
    return category, signals


def execution_events(turns, calls):
    turns_known, calls_known = turns is not None, calls is not None
    turns, calls = turns or [], calls or []
    return {
        "tool_turns_observed": turns_known, "primitive_calls_observed": calls_known,
        "tool_turn_count": len(turns) if turns_known else None,
        "unsuccessful_tool_turns": sum(t.get("ok") is False for t in turns) if turns_known else None,
        "tool_turn_error_indices": [t.get("index", i) for i, t in enumerate(turns) if t.get("ok") is False],
        "sandbox_flagged_turns": sum(bool(t.get("sandbox_flags")) for t in turns) if turns_known else None,
        "primitive_call_count": len(calls) if calls_known else None,
        "unsuccessful_primitive_calls": sum(c.get("ok") is False for c in calls) if calls_known else None,
        "primitive_error_indices": [c.get("index", i) for i, c in enumerate(calls) if c.get("ok") is False],
        "observation_calls": sum(c.get("stateful") is False for c in calls) if calls_known else None,
        "stateful_calls": sum(c.get("stateful") is True for c in calls) if calls_known else None,
        "tool_turn_elapsed_s": sum(t.get("elapsed_s", 0) for t in turns) if turns_known else None,
        "note": "Tool turns and nested primitive calls overlap; their errors and elapsed times are not additive.",
    }


def read_sealed(archive, prefix, name, expected):
    path = prefix + name
    if name not in expected:
        return None
    try:
        member = archive.getmember(path)
    except KeyError as exc:
        raise ValueError("sealed member missing: " + path) from exc
    if not member.isfile():
        raise ValueError("sealed member is not a regular file")
    raw = archive.extractfile(member).read()
    if digest(raw) != expected[name]:
        raise ValueError("sealed member digest differs: " + path)
    if name.endswith(".jsonl"):
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    return json.loads(raw)


def verified_manual_reviews(folder, audit, archive, provenance):
    """Verify review coverage and citations, without treating prose as causal proof."""
    path = Path(folder) / "cause-review.json"
    if not path.exists():
        return {}, None
    raw = path.read_bytes()
    document = json.loads(raw)
    if (document.get("status") != "complete_batch_manual_review_with_verified_provenance"
            or document.get("complete_failed_case_coverage") is not True
            or document.get("protocol_sha256") != audit["protocol_sha256"]
            or any(document.get(k) != provenance[k] for k in ("archive_sha256", "audit_sha256"))):
        raise ValueError("manual review provenance differs from published batch")
    count = validate_reviews(document, audit, archive)
    if document.get("reviewed_case_count") != count:
        raise ValueError("manual review count differs")
    reviews = {r["case_id"]: r for r in document["reviews"]}
    if any(len(set(r["cause_labels"])) != len(r["cause_labels"]) for r in reviews.values()):
        raise ValueError("duplicate manual cause label within episode")
    return reviews, {"path": f"batches/{audit['batch_id']}/cause-review.json",
                     "sha256": digest(raw), "reviewed_cases": count,
                     "revalidated_with_sha256": digest((ROOT / "scripts/publish_agent_evaluation_cause_review.py").read_bytes())}


def verify_result_identity(case, row, result):
    # A boot error can carry success=False without a native-state observation.
    # Retain the audit's unknown verdict; only compare observed native verdicts.
    if result and (result["case"] != case or (row["native_success"] is not None
                   and result.get("success") is not row["native_success"])):
        raise ValueError("result identity or verdict differs")


def inventory(protocol, releases):
    report, releases = aggregate(protocol, releases), Path(releases)
    expected_rows = {r["case"]["id"]: r for r in report["rows"]}
    rows, batches, review_sources = [], [], []
    for provenance in report["batches"]:
        batch = provenance["batch_id"]
        folder = releases / "batches" / batch
        audit = json.loads((folder / "audit.json").read_bytes())
        with tarfile.open(folder / "evidence.tar.gz", "r:gz") as archive:
            reviews, review_source = verified_manual_reviews(folder, audit, archive, provenance)
            if review_source:
                review_sources.append(review_source)
            for row in audit["rows"]:
                case = row["case"]
                if row != expected_rows[case["id"]]:
                    raise ValueError("batch and aggregate evidence differs")
                prefix = batch + "/" + case["id"] + "/episode/"
                result = read_sealed(archive, prefix, "result.json", {"result.json": row["result_sha256"]}) if row["result_sha256"] else None
                sealed = (result or {}).get("evidence_sha256", {})
                verify_result_identity(case, row, result)
                sources = {name: read_sealed(archive, prefix, name, sealed) for name in
                           ("final_state.json", "card.json", "tool_turns.json", "calls.jsonl", "generation.json")}
                category, signals = stopping_condition(row, result, sources["final_state.json"], sources["card.json"])
                events = execution_events(sources["tool_turns.json"], sources["calls.jsonl"])
                required = row["native_success"] is not True
                review = reviews.get(case["id"])
                rows.append({"case": case, "terminal_category": category, "signals": signals, "events": events,
                    "status": row["status"], "env_steps": row["env_steps"],
                    "requires_cause_review": required,
                    "needs_cause_review": required and review is None,
                    "cause_labels": review["cause_labels"] if review else [],
                    "cause_review_status": "reviewed_with_verified_provenance" if review else "pending" if required else "not_required",
                    "cause_review_source": {**review_source, "case_id": case["id"]} if review else None,
                    "model_finish_status": ((result or {}).get("finish") or {}).get("status"),
                    "helper_generations": row["roles"].get("helper_generation", 0),
                    "explicit_think_actions": row.get("explicit_think_actions"),
                    "source": {"archive": f"batches/{batch}/evidence.tar.gz", "member_prefix": prefix,
                               "archive_sha256": provenance["archive_sha256"], "result_sha256": row["result_sha256"],
                               "inspected_member_sha256": {k: sealed[k] for k in sources if k in sealed}}})
        batches.append(provenance)
    groups = []
    for key in sorted({(r["case"]["panel"], r["case"]["method"], r["case"]["effort"]) for r in rows}):
        selected = [r for r in rows if tuple(r["case"][k] for k in ("panel", "method", "effort")) == key]
        groups.append({"panel": key[0], "method": key[1], "effort": key[2], "attempted": len(selected),
                       "terminal_categories": dict(Counter(r["terminal_category"] for r in selected)),
                       "successful_episodes_with_tool_errors": sum(r["signals"]["native_success"] is True and
                           (r["events"]["unsuccessful_tool_turns"] or 0) > 0 for r in selected),
                       "episodes_with_unknown_tool_events": sum(not r["events"]["tool_turns_observed"] for r in selected),
                       "needs_cause_review": sum(r["needs_cause_review"] for r in selected)})
    pending = [r["case"]["id"] for r in rows if r["needs_cause_review"]]
    return {"schema": "surrol-agent-outcome-index-v2", "protocol_sha256": report["protocol_sha256"],
            "full_matrix_audited": report["full_matrix_audited"], "audited_episodes": len(rows),
            "terminal_categories": dict(Counter(r["terminal_category"] for r in rows)),
            "cause_review_queue": pending, "cause_review_complete": not pending,
            "cause_review_scope": "published audited episodes only; not the uncompleted formal matrix",
            "cause_review_required_cases": sum(r["requires_cause_review"] for r in rows),
            "cause_review_completed_cases": sum(r["cause_review_status"] == "reviewed_with_verified_provenance" for r in rows),
            "manual_label_counts_nonexclusive": dict(Counter(label for r in rows for label in r["cause_labels"])),
            "manual_review_sources": review_sources,
            "interpretation": "Machine stopping conditions and verified-source manual descriptions are separate. Labels can overlap; provenance does not establish counterfactual causation.",
            "groups": groups, "rows": rows, "batches": batches,
            "indexer_sha256": digest(Path(__file__).read_bytes())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--releases", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = inventory(args.protocol, args.releases)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "outcomes.json").write_bytes((json.dumps(result, indent=2)+"\n").encode())
    with (args.out / "episode_events.csv").open("w", encoding="utf-8", newline="") as stream:
        fields = ("id", "panel", "task", "seed", "method", "effort", "terminal_category", "native_success",
                  "infrastructure_failure", "env_steps", "unsuccessful_tool_turns", "unsuccessful_primitive_calls",
                  "requires_cause_review", "needs_cause_review", "cause_review_status")
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in result["rows"]:
            all_fields = {**row["case"], **row, **row["signals"], **row["events"]}
            writer.writerow({k: all_fields[k] for k in fields})
    print(json.dumps({"audited": result["audited_episodes"], "terminal_categories": result["terminal_categories"],
                      "needs_cause_review": len(result["cause_review_queue"])}))
