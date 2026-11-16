"""Decompose the completed training pilot's cache ledger; never read dev outcomes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audit_appworld_budget_pilot import audit, read, require, sha
from repro.appworld_online.episode import write


def profile(protocol, run):
    frozen = ROOT / "results/appworld-budget-pilot-v1-20261116/audit.json"
    require(audit(protocol, run) == read(frozen), "Original pilot no longer reproduces its full audit")
    rows = []
    for case_index in range(4):
        folder = run / f"case-{case_index:02d}"
        result = read(folder / "result.json")
        previous = None
        for record in result["request_records"]:
            call = folder / f"request-{record['index']:03d}"
            body = read(call / "request.body")
            sizes = {key: 0 for key in ("initial_user", "assistant", "tool", "later_user")}
            for index, message in enumerate(body["messages"]):
                key = "initial_user" if index == 0 else message["role"] if message["role"] in ("assistant", "tool") else "later_user"
                sizes[key] += len(json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode())
            prefix_same = None if previous is None else (
                previous["messages"] == body["messages"][:len(previous["messages"])] and
                {key: value for key, value in previous.items() if key != "messages"} ==
                {key: value for key, value in body.items() if key != "messages"}
            )
            usage = record["usage"]
            rows.append({"task_id": result["config"]["task_id"], "effort": result["config"]["effort"],
                         "call": record["index"], "input_tokens": usage["input_tokens"],
                         "cached_input_tokens": usage["cached_input_tokens"],
                         "uncached_input_tokens": usage["input_tokens"] - usage["cached_input_tokens"],
                         "output_tokens": usage["output_tokens"], "reasoning_tokens": usage["reasoning_output_tokens"],
                         "message_bytes": sizes, "prior_request_is_unchanged_prefix": prefix_same,
                         "request_sha256": record["request_sha256"], "response_sha256": record["response_sha256"]})
            previous = body
    totals = {}
    for effort in ("high", "low"):
        selected = [row for row in rows if row["effort"] == effort]
        sizes = {key: sum(row["message_bytes"][key] for row in selected) for key in selected[0]["message_bytes"]}
        denominator = sum(sizes.values())
        totals[effort] = {"calls": len(selected), "message_bytes": sizes,
                          "message_byte_shares": {key: value / denominator for key, value in sizes.items()},
                          "uncached_input_tokens": sum(row["uncached_input_tokens"] for row in selected),
                          "first_call_uncached_tokens": sum(row["uncached_input_tokens"] for row in selected if row["call"] == 1)}
    special = {row["effort"]: row for row in rows if row["task_id"] == "692c77d_1" and row["call"] == 3}
    require(special["high"]["input_tokens"] == special["low"]["input_tokens"] == 9101, "Call identity changed")
    require(special["low"]["prior_request_is_unchanged_prefix"] is True, "Low request prefix changed")
    gap = special["low"]["uncached_input_tokens"] - special["high"]["uncached_input_tokens"]
    overall = totals["low"]["uncached_input_tokens"] - totals["high"]["uncached_input_tokens"]
    return {"schema": "appworld-pilot-cache-profile-v1", "source_sha256": sha(Path(__file__)),
            "pilot_audit_sha256": sha(frozen), "new_model_calls": 0, "new_world_executions": 0,
            "dev_outcomes_read": False, "call_count": len(rows), "totals": totals, "calls": rows,
            "arithmetic_decomposition": {"task_id": "692c77d_1", "call": 3,
                "low_minus_high_uncached_this_call": gap, "low_minus_high_uncached_other_calls": overall - gap,
                "low_minus_high_uncached_all_calls": overall},
            "limits": ["This is a decomposition of observed usage, not a cache-hit counterfactual or causal effort estimate.",
                       "Prior request JSON remains a prefix, but upstream cache/routing state and billing are not visible.",
                       "Byte shares cover serialized messages, exclude tool schemas/HTTP headers, and are not token or cost shares."]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = profile(args.protocol, args.run)
    write(args.output, result)
    print(json.dumps({key: result[key] for key in ("call_count", "totals", "arithmetic_decomposition")}))


if __name__ == "__main__":
    main()
