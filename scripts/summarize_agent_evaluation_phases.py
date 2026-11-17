"""Bind observed request waits and tool-turn durations without subtracting clocks.

Postprocessing only. Tool turns include interpreter/adapter work and can include
nested helper requests. These intervals overlap and are not an additive timing
decomposition or measurements of unobserved model reasoning or pure physics.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.aggregate_agent_evaluation_campaign import aggregate
from scripts.analyze_agent_evaluation import metric, summary


def summarize(report, index):
    if report["protocol_sha256"] != index["protocol_sha256"]:
        raise ValueError("protocol identities differ")
    if report["full_matrix_audited"] != index["full_matrix_audited"]:
        raise ValueError("matrix completeness differs")
    batches = {b["batch_id"]: b for b in report["batches"]}
    if (len(batches) != len(report["batches"]) or len(batches) != len(index["batches"])
            or batches != {b["batch_id"]: b for b in index["batches"]}):
        raise ValueError("audited batch identities differ")
    rows = {r["case"]["id"]: r for r in report["rows"]}
    events = {r["case"]["id"]: r for r in index["rows"]}
    if len(rows) != len(report["rows"]) or len(events) != len(index["rows"]) or rows.keys() != events.keys():
        raise ValueError("case coverage differs or contains duplicates")
    joined = []
    for identity, row in rows.items():
        event = events[identity]
        if row["case"] != event["case"] or row["result_sha256"] != event["source"]["result_sha256"]:
            raise ValueError("case or result identity differs")
        archive = event["source"]["archive"].split("/")
        if len(archive) != 3 or archive[0] != "batches" or archive[2] != "evidence.tar.gz":
            raise ValueError("unexpected source archive path")
        if batches[archive[1]]["archive_sha256"] != event["source"]["archive_sha256"]:
            raise ValueError("source archive identity differs")
        measured = event["events"]
        joined.append({"case_id": identity,
            **{k: row["case"][k] for k in ("panel", "task", "seed", "method", "effort")},
            "native_success": row["native_success"],
            "request_wait_s": metric(row, "request_wait_s"),
            "tool_turn_elapsed_s": measured["tool_turn_elapsed_s"] if measured["tool_turns_observed"] else None,
            "protocol_return_time_s": metric(row, "protocol_return_time_s"),
            "process_wall_s": metric(row, "process_wall_s")})
    fields = ("request_wait_s", "tool_turn_elapsed_s", "protocol_return_time_s", "process_wall_s")
    groups = []
    for key in sorted({tuple(r[k] for k in ("panel", "method", "effort")) for r in joined}):
        selected = [r for r in joined if tuple(r[k] for k in ("panel", "method", "effort")) == key]
        groups.append({"panel": key[0], "method": key[1], "effort": key[2], "attempted": len(selected),
            "confirmed_native_successes": sum(r["native_success"] is True for r in selected),
            "times": {name: summary([r[name] for r in selected]) for name in fields}})
    return {"schema": "surrol-agent-evaluation-observed-phases-v1",
        "protocol_sha256": report["protocol_sha256"],
        "full_matrix_audited": report["full_matrix_audited"], "audited_episodes": len(joined),
        "interpretation": "All-attempt observed intervals; not additive. Request waits include transport and service work. Tool turns include adapter/interpreter work and can include nested helper requests. Missing observations are not zero-filled; no internal reasoning or pure-simulation time is inferred.",
        "batch_provenance": report["batches"], "groups": groups, "rows": joined}


def csv_write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--releases", required=True, type=Path)
    parser.add_argument("--outcomes", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--interim", action="store_true")
    args = parser.parse_args()
    report = aggregate(args.protocol, args.releases)
    if not report["full_matrix_audited"] and not args.interim:
        raise SystemExit("Full matrix incomplete; explicit --interim required.")
    raw_index = args.outcomes.read_bytes()
    result = summarize(report, json.loads(raw_index))
    result["outcome_index_sha256"] = hashlib.sha256(raw_index).hexdigest()
    result["source_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "phases.json").write_bytes((json.dumps(result, indent=2, allow_nan=False)+"\n").encode())
    csv_write(args.out / "episode_phases.csv", result["rows"])
    flat = []
    for g in result["groups"]:
        row = {k: g[k] for k in ("panel", "method", "effort", "attempted", "confirmed_native_successes")}
        for name, values in g["times"].items():
            row.update({name+"_"+field: value for field, value in values.items()})
        flat.append(row)
    csv_write(args.out / "configuration_phases.csv", flat)
    print(json.dumps({"audited_episodes": result["audited_episodes"], "groups": len(flat),
                      "full_matrix_audited": result["full_matrix_audited"]}))
