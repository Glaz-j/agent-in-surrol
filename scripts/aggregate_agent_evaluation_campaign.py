"""Combine immutable batch audits and verify cross-batch pairing and coverage."""
from __future__ import annotations
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.agent_evaluation.transport import encode
from repro.agent_evaluation_campaign.design import build_cases, batches
from scripts.audit_agent_evaluation_campaign import FIELDS, check, read, sha


def register_pairing(row, parity, physical, physical_groups):
    if row["pairing"] is None:
        return
    case = row["case"]
    key = case["task"], case["seed"]
    check(parity.setdefault(key, row["pairing"]) == row["pairing"], "cross-batch state/context/runtime parity differs")
    identity = row["physical_initial_identity"]
    check(physical.setdefault(key, identity) == identity, "physical initial state differs")
    physical_groups[case["task"], identity].add(case["seed"])


def aggregate(protocol_path, releases):
    plan, releases = read(protocol_path), Path(releases)
    check(hashlib.sha256(encode({k: v for k, v in plan.items() if k != "sha256"})).hexdigest() == plan["sha256"], "protocol digest")
    check(plan["cases"] == build_cases(plan["seeds"], plan["selected_attenuation_gain"], schedule_seed=plan["schedule_seed"])
          and plan["batches"] == batches(plan["cases"]), "registered full matrix differs")
    expected = {case["id"]: case for case in plan["cases"]}
    reports = []
    for path in sorted((releases / "batches").glob("*/audit.json")):
        report, metadata = read(path), read(path.with_name("archive.json"))
        check(sha(path) == metadata["audit_sha256"], "published audit digest differs")
        check(sha(path.with_name("evidence.tar.gz")) == metadata["archive_sha256"], "published archive digest differs")
        check(report["protocol_sha256"] == plan["sha256"], "batch uses another formal protocol")
        reports.append((report, {"batch_id": report["batch_id"], "audit_sha256": sha(path),
                               "archive_sha256": metadata["archive_sha256"]}))
    reports.sort(key=lambda pair: pair[0]["batch_index"])
    rows, links, seen, parity, physical, physical_groups = [], [], set(), {}, {}, defaultdict(set)
    requests = metered_tokens = 0
    for index, (report, provenance) in enumerate(reports):
        check(report["batch_index"] == index and report["batch_id"] == plan["batches"][index]["id"], "published batches are not a contiguous prefix")
        check(report["attempted_in_full"] and report["attempted"] == report["planned"] == len(report["rows"])
              == len(plan["batches"][index]["indices"]), "published main batch is incomplete")
        check([row["case"] for row in report["rows"]] == [plan["cases"][i] for i in plan["batches"][index]["indices"]], "batch case order differs")
        for row in report["rows"]:
            case = row["case"]
            check(case["id"] not in seen and expected[case["id"]] == case, "duplicate or modified formal case")
            seen.add(case["id"])
            register_pairing(row, parity, physical, physical_groups)
            rows.append(row)
            requests += row["requests"]
            metered_tokens += row["meter_usage"]["total_tokens"]["known_sum"]
        check(report["reported_campaign_client_requests"] == requests
              and report["reported_campaign_known_tokens"] == metered_tokens, "campaign dispatcher cumulative counters differ")
        links.append(provenance)
    groups = []
    for panel, method, effort in sorted({(c["panel"], c["method"], c["effort"]) for c in plan["cases"]}):
        selected = [r for r in rows if (r["case"]["panel"], r["case"]["method"], r["case"]["effort"]) == (panel, method, effort)]
        usage = {key: {"known_sum": sum(r["usage"][key]["known_sum"] for r in selected),
                       "unknown_records": sum(r["usage"][key]["unknown_records"] for r in selected)} for key in FIELDS}
        uncached = (usage["input_tokens"]["known_sum"] - usage["cached_input_tokens"]["known_sum"]
                    if selected and usage["input_tokens"]["unknown_records"] == usage["cached_input_tokens"]["unknown_records"] == 0 else None)
        groups.append({"panel": panel, "method": method, "effort": effort,
                       "planned": sum((c["panel"], c["method"], c["effort"]) == (panel, method, effort) for c in plan["cases"]),
                       "attempted": len(selected), "confirmed_native_successes": sum(r["native_success"] is True for r in selected),
                       "unknown_native_verdicts": sum(r["native_success"] is None for r in selected),
                       "infrastructure_failures": sum(r["infrastructure_failure"] for r in selected),
                       "requests": sum(r["requests"] for r in selected), "usage": usage,
                       "uncached_input_tokens": uncached})
    complete = len(seen) == len(plan["cases"])
    return {"schema": "surrol-agent-evaluation-aggregate-v1", "protocol_sha256": plan["sha256"],
            "planned_episodes": len(plan["cases"]), "audited_episodes": len(rows), "unattempted_or_unpublished_episodes": len(plan["cases"]) - len(rows),
            "full_matrix_audited": complete, "audited_batches": len(reports), "planned_batches": len(plan["batches"]),
            "confirmed_native_successes": sum(r["native_success"] is True for r in rows),
            "unknown_native_verdicts": sum(r["native_success"] is None for r in rows),
            "infrastructure_failures": sum(r["infrastructure_failure"] for r in rows),
            "client_requests": requests, "metered_known_tokens": metered_tokens,
            "verified_scene_ids": len(parity), "distinct_physical_initial_states_within_task": len(physical_groups),
            "duplicate_physical_scene_groups": [{"task": task, "physical_identity": identity, "seeds": sorted(seeds)}
                                                for (task, identity), seeds in physical_groups.items() if len(seeds) > 1],
            "runtime_identities": sorted({p["runtime_sha256"] for p in parity.values()}),
            "cross_batch_pairing_verified_for_available_evidence": True, "groups": groups, "batches": links,
            "aggregator_sha256": sha(__file__), "rows": rows}


def write_progress(report, path):
    lines = ["# Formal evaluation progress", "",
             f"Audited **{report['audited_episodes']}/{report['planned_episodes']}** episodes in **{report['audited_batches']}/{report['planned_batches']}** batches. "
             f"Confirmed native successes: **{report['confirmed_native_successes']}**. Unknown native verdicts: **{report['unknown_native_verdicts']}**. "
             f"Infrastructure failures: **{report['infrastructure_failures']}**.", "",
             "This ledger covers published audited batches. A live dispatch may have additional unreviewed cases. Partial coverage must not be interpreted as a complete benchmark result or a framework ranking.", "",
             f"Client requests: **{report['client_requests']:,}**. Dispatcher-known total tokens: **{report['metered_known_tokens']:,}**. "
             f"Verified scene IDs: **{report['verified_scene_ids']}**; distinct physical initial states within task: **{report['distinct_physical_initial_states_within_task']}**.", "",
             "| Panel | Audited episodes | Planned episodes | Confirmed successes |", "|---|---:|---:|---:|"]
    for panel in ("B0", "B1", "B2", "B3"):
        groups = [g for g in report["groups"] if g["panel"] == panel]
        lines.append(f"| {panel} | {sum(g['attempted'] for g in groups)} | {sum(g['planned'] for g in groups)} | {sum(g['confirmed_native_successes'] for g in groups)} |")
    lines.extend(["", "Each batch includes its raw evidence archive and independent audit. The aggregate verifies duplicate-free protocol coverage, shared-scene physical/context/runtime fingerprints across batches, and cumulative dispatcher counters. The full machine-readable ledger retains unknown usage separately.", "",
                  "## Published batches", ""])
    lines.extend(f"- [{item['batch_id']}](batches/{item['batch_id']}/findings.md)" for item in report["batches"])
    Path(path).write_bytes(("\n".join(lines) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--releases", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--progress", type=Path)
    args = parser.parse_args()
    report = aggregate(args.protocol, args.releases)
    args.out.write_bytes(encode(report))
    if args.progress:
        write_progress(report, args.progress)
    print(json.dumps({k: report[k] for k in ("audited_episodes", "confirmed_native_successes", "audited_batches", "full_matrix_audited")}))
