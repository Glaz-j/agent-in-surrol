"""Audit all fixed-effort pilot attempts and compare paired native outcomes."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.budget_pilot.study import read, sha, validate, TASKS
from repro.repair.generation import _usage


def require(value, message):
    if not value:
        raise ValueError(message)


def describe(values):
    values = sorted(v for v in values if v is not None)
    return {"n": len(values), "sum": sum(values), "median": statistics.median(values) if values else None,
            "p90": values[math.ceil(.9 * len(values)) - 1] if values else None,
            "max": max(values) if values else None}


def totals(rows):
    fields = ("input_tokens", "cached_input_tokens", "uncached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")
    return {key: {"known_sum": sum(r["tokens"][key]["known_sum"] for r in rows),
                  "unknown_records": sum(r["tokens"][key]["unknown_records"] for r in rows)} for key in fields}


def audit(freeze_path, run):
    frozen, run = validate(freeze_path), Path(run)
    summary = read(run / "summary.json")
    require(summary["status"] == "completed", "pilot incomplete; report retained interruption separately")
    require(read(run / "freeze.json") == frozen and summary["freeze_sha256"] == frozen["sha256"], "protocol differs")
    require(len(summary["attempts"]) == len(frozen["cases"]) == 20, "missing/extra attempts")
    rows = []
    for case, receipt in zip(frozen["cases"], summary["attempts"]):
        parent = run / case["id"]
        folder = parent / "episode"
        result = read(folder / "result.json")
        measurement = read(parent / "measurement.json")
        process = read(parent / "process.json")
        require(receipt["case"] == case == result["case"] == read(parent / "dispatch.json")["case"], "case mismatch")
        require(receipt["result_sha256"] == measurement["native_result_sha256"] == sha(folder / "result.json"), "result hash mismatch")
        require(measurement["protocol_sha256"] == frozen["sha256"], "measurement protocol mismatch")
        require(process["exit_code"] == 0 and not process["timed_out"], "process failure")
        require(not result["provider_failed"] and not result["infrastructure_failed"], "infrastructure fault")
        require(result["candidate"] == {"operating_policy": ""}, "non-native policy")
        require(result["prompt_sha256"] == result["native_prompt_sha256"] == sha(folder / "prompt.txt") == sha(folder / "native_prompt.txt"), "prompt changed")
        require(result["budget_s"] == 900 and result["model_call_cap"] == 40 and result["max_output_tokens"] == 8192, "native limits changed")
        expected_config = [{"requested_effort": case["effort"], "changed_fields": [] if case["effort"] == "high" else ["extra_body.reasoning_effort"]}]
        require(measurement["configuration"] == expected_config, "runtime override mismatch")
        for name, checksum in result["evidence_sha256"].items():
            path = (folder / name).resolve()
            require(path.is_relative_to(folder.resolve()) and sha(path) == checksum, "sealed evidence mismatch")
        accounting = result["accounting"]
        require(accounting["local_retries"] == accounting["cached_responses_consumed"] == 0, "unexpected retry/program reuse")
        records = accounting["model_records"]
        require(accounting["model_calls"] == result["model_calls"] == len(records) <= 40, "call count mismatch")
        require([r["attempt"] for r in records] == list(range(1, len(records) + 1)), "missing call index")
        require(len(list((folder / "arbitration").glob("model_*"))) == len(records), "unaccounted call folder")
        usages = []
        for record in records:
            call = folder / "arbitration" / f"model_{record['attempt']:02d}"
            require(read(call / "record.json") == record and record["status"] == "valid_reply", "call receipt mismatch")
            require(sha(call / "request.body") == record["request_sha256"] and sha(call / "response.body") == record["response_sha256"], "wire identity mismatch")
            body, response = read(call / "request.body"), read(call / "response.body")
            require(body["model"] == response["model"] == "gpt-6-astra" and body["reasoning_effort"] == case["effort"] and body["max_tokens"] == 8192, "request/response config mismatch")
            usage = _usage(response)
            require(usage == record["tokens"], "raw usage mismatch")
            usage["uncached_input_tokens"] = None if usage["cached_input_tokens"] is None else usage["input_tokens"] - usage["cached_input_tokens"]
            usages.append(usage)
        states = read(folder / "final_state.json")
        endpoint = any(s.get("success", False) for s in states)
        if case["task"] == "ActiveTrack":
            endpoint = endpoint or any(s["truncated"] and not s["lost"] for s in states)
        require(result["success"] == endpoint == receipt["success"], "environment verdict mismatch")
        physical, protocol = measurement["environment_verdict_time_s"], measurement["protocol_return_time_s"]
        require((physical is not None) == endpoint, "missing or spurious environment completion time")
        require(protocol is not None and protocol >= 0 and (physical is None or 0 <= physical <= protocol), "invalid timing order")
        if endpoint:
            require(0 <= measurement["first_success_step"] <= result["env_steps"], "invalid success step")
        token_totals = {k: {"known_sum": sum(u[k] for u in usages if u[k] is not None), "unknown_records": sum(u[k] is None for u in usages)} for k in usages[0]}
        for key, value in token_totals.items():
            if key != "uncached_input_tokens" and value["unknown_records"] == 0:
                require(accounting[key] == value["known_sum"], "accounting total mismatch")
        rows.append({"case": case, "result_sha256": sha(folder / "result.json"), "measurement_sha256": sha(parent / "measurement.json"),
                     "process_sha256": sha(parent / "process.json"), "sealed_files": len(result["evidence_sha256"]),
                     "success": endpoint, "status": result["status"], "protocol_complete": result["status"] == "completed",
                     "model_calls": len(records), "tokens": token_totals, "env_steps": result["env_steps"],
                     "environment_verdict_time_s": physical, "protocol_return_time_s": protocol,
                     "model_wait_s": accounting["model_wait_s"], "execution_s": result["execution_s"], "process_wall_s": process["wall_s"],
                     "initial_identity": {k: result[k] for k in ("initial_scene_sha256", "initial_observation_sha256", "initial_images", "trajectory_sha256", "native_prompt_sha256")}})
    pairs = []
    for task in TASKS:
        high, low = [next(r for r in rows if r["case"]["task"] == task and r["case"]["effort"] == e) for e in ("high", "low")]
        require(high["initial_identity"] == low["initial_identity"], "paired scenes/observations/prompts differ")
        pairs.append({"task": task, "high_success": high["success"], "low_success": low["success"],
                      "high_protocol_complete": high["protocol_complete"], "low_protocol_complete": low["protocol_complete"],
                      "high_calls": high["model_calls"], "low_calls": low["model_calls"],
                      "environment_loss": high["success"] and not low["success"],
                      "protocol_loss": high["protocol_complete"] and not low["protocol_complete"]})
    arms = {}
    for effort in ("high", "low"):
        rs = [r for r in rows if r["case"]["effort"] == effort]
        arms[effort] = {"n": len(rs), "successes": sum(r["success"] for r in rs),
                        "protocol_completions": sum(r["protocol_complete"] for r in rs),
                        "model_calls": sum(r["model_calls"] for r in rs), "tokens": totals(rs),
                        "all_attempt_protocol_time_s": describe([r["protocol_return_time_s"] for r in rs]),
                        "all_attempt_process_time_s": describe([r["process_wall_s"] for r in rs]),
                        "successful_goal_time_s": describe([r["environment_verdict_time_s"] for r in rs if r["case"]["task"] != "ActiveTrack"]),
                        "active_track": [{"success": r["success"], "horizon_time_s": r["environment_verdict_time_s"]} for r in rs if r["case"]["task"] == "ActiveTrack"]}
    h, l = arms["high"], arms["low"]
    usage_known = all(a["tokens"][k]["unknown_records"] == 0 for a in (h, l) for k in ("input_tokens", "output_tokens"))
    gate = {"no_paired_new_environment_or_protocol_failure": not any(p["environment_loss"] or p["protocol_loss"] for p in pairs),
            "output_saving_at_least_10_percent": usage_known and l["tokens"]["output_tokens"]["known_sum"] <= .9 * h["tokens"]["output_tokens"]["known_sum"],
            "no_more_model_calls": l["model_calls"] <= h["model_calls"],
            "no_more_total_input_tokens": usage_known and l["tokens"]["input_tokens"]["known_sum"] <= h["tokens"]["input_tokens"]["known_sum"]}
    return {"schema": "native-fixed-budget-pilot-audit-v1", "complete": True, "freeze_sha256": frozen["sha256"],
            "auditor_sha256": sha(Path(__file__)), "summary_sha256": sha(run / "summary.json"),
            "new_episodes": 20, "all_attempt_tokens": totals(rows), "rows": rows, "pairs": pairs, "arms": arms,
            "gate": gate, "gate_passed": all(gate.values()), "noninferiority_established": False,
            "actual_cost_or_causal_speed_claim": False, "upstream_retry_cost_known": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = audit(args.freeze, args.run)
    with Path(args.out).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({k: result[k] for k in ("complete", "new_episodes", "arms", "gate", "gate_passed")}))
