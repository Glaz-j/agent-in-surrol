"""Verify completed request-only probe receipts and publish non-content evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.probe_evaluation_effort import validate, digest, encode, request_bytes, _usage


def audit(protocol_path, run):
    protocol = validate(protocol_path)
    run = Path(run)
    summary = json.loads((run / "summary.json").read_bytes())
    if summary["status"] != "completed" or len(summary["attempts"]) != 12:
        raise ValueError("probe incomplete; preserve interruption instead of publishing success")
    if json.loads((run / "protocol.json").read_bytes()) != protocol or summary["protocol_sha256"] != protocol["sha256"]:
        raise ValueError("run protocol mismatch")
    rows, seals = [], {}
    for case, listed in zip(protocol["cases"], summary["attempts"]):
        folder = run / f"request_{case['index']:02d}"
        claim = json.loads((folder / "claim.json").read_bytes())
        record = json.loads((folder / "record.json").read_bytes())
        process = json.loads((folder / "process.json").read_bytes())
        if claim != case or record != listed or process != {"returncode": 0, "timeout": False}:
            raise ValueError("attempt/summary/process mismatch")
        raw = (folder / "request.body").read_bytes()
        expected = request_bytes((ROOT / case["source"]).read_bytes(), case["effort"])
        response_raw = (folder / "response.body").read_bytes()
        response = json.loads(response_raw)
        if raw != expected or digest(raw) != record["request_sha256"] or digest(response_raw) != record["response_sha256"]:
            raise ValueError("request/response identity mismatch")
        if record["status"] != "completed" or record["http_status"] != 200 or record["usage"] != _usage(response):
            raise ValueError("usage or status mismatch")
        if record["index"] != case["index"] or record["effort"] != case["effort"] or record["phase"] != case["historical_phase"]:
            raise ValueError("case labels mismatch")
        if record["response_model"] != response["model"] or response["model"] != protocol["model"]:
            raise ValueError("response model differs")
        if record["finish_reasons"] != [c.get("finish_reason") for c in response.get("choices", [])]:
            raise ValueError("finish metadata mismatch")
        if record["tool_call_count"] != sum(len(c.get("message", {}).get("tool_calls") or []) for c in response.get("choices", [])):
            raise ValueError("tool call metadata mismatch")
        rows.append(record)
        for name in ["claim.json", "record.json", "process.json", "request.body", "response.body"]:
            seals[f"{folder.name}/{name}"] = digest((folder / name).read_bytes())
    grouped = []
    for phase in ["initial_generation", "continuation"]:
        for effort in ["low", "medium", "high"]:
            selected = [r for r in rows if r["phase"] == phase and r["effort"] == effort]
            grouped.append({"phase": phase, "effort": effort, "n": len(selected),
                            "reported_reasoning_tokens": [r["usage"]["reasoning_output_tokens"] for r in selected],
                            "reported_output_tokens": [r["usage"]["output_tokens"] for r in selected],
                            "cached_input_tokens": [r["usage"]["cached_input_tokens"] for r in selected],
                            "wall_s": [r["wall_s"] for r in selected],
                            "median_wall_s": statistics.median(r["wall_s"] for r in selected)})
    totals = {key: {"known_sum": sum(r["usage"][key] for r in rows if r["usage"][key] is not None),
                    "unknown_records": sum(r["usage"][key] is None for r in rows)} for key in rows[0]["usage"]}
    return {"schema": "evaluation-effort-probe-audit-v1", "verified_client_requests": 12,
            "protocol_sha256": protocol["sha256"], "summary_file_sha256": digest((run / "summary.json").read_bytes()),
            "auditor_sha256": digest(Path(__file__).read_bytes()), "source_files": seals,
            "only_effort_changed_within_context": True, "rows": rows, "groups": grouped, "totals": totals,
            "new_robot_episodes": 0, "upstream_attempt_count": None, "upstream_output_cap_verified": False,
            "upstream_effort_execution_proven": False, "robot_success_or_speed_claim": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = audit(args.protocol, args.run)
    with Path(args.out).open("xb") as stream:
        stream.write(encode(result))
    print(json.dumps({"verified_client_requests": result["verified_client_requests"], "groups": result["groups"], "totals": result["totals"]}))
