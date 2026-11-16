"""Verify the bounded GEPA continuation, its native comparison and total spending."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.gepa_bounded_retry.study import validate, OLD_RUN
from repro.online_methods.gepa_adapter import attach_policy, candidate_text, objective
from repro.online_methods.study import public_messages, read, sha
from repro.repair.generation import _usage

TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "uncached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")


def require(value, message):
    if not value:
        raise ValueError(message)


def token_totals(records):
    values = []
    for record in records:
        usage = dict(record["tokens"] or {})
        cached, inp = usage.get("cached_input_tokens"), usage.get("input_tokens")
        usage["uncached_input_tokens"] = None if cached is None or inp is None else inp - cached
        values.append(usage)
    return {key: {"known_sum": sum(v[key] for v in values if v.get(key) is not None),
                  "unknown_records": sum(v.get(key) is None for v in values)} for key in TOKEN_FIELDS}


def add_totals(items):
    return {key: {"known_sum": sum(v[key]["known_sum"] for v in items),
                  "unknown_records": sum(v[key]["unknown_records"] for v in items)} for key in TOKEN_FIELDS}


def audit_model_records(folder, accounting, *, effort="high"):
    records = accounting["model_records"]
    require(accounting["model_calls"] == len(records), "model call count differs")
    require(not accounting["provider_failed"] and accounting["local_retries"] == accounting["cached_responses_consumed"] == 0, "unexpected provider/retry/replay outcome")
    require([r["attempt"] for r in records] == list(range(1, len(records) + 1)), "missing model attempt")
    require(len(list(folder.glob("model_*"))) == len(records), "unaccounted model attempt")
    for record in records:
        path = folder / f"model_{record['attempt']:02d}"
        require(read(path / "record.json") == record and record["status"] == "valid_reply", "model receipt mismatch")
        require(sha(path / "request.body") == record["request_sha256"] and sha(path / "response.body") == record["response_sha256"], "model wire hash differs")
        body, response = read(path / "request.body"), read(path / "response.body")
        require(body["model"] == response["model"] == "gpt-6-astra" and body["reasoning_effort"] == effort and body["max_tokens"] == 8192, "model configuration differs")
        require(record["tokens"] == _usage(response), "usage differs from raw response")
    totals = token_totals(records)
    for key in TOKEN_FIELDS:
        if key != "uncached_input_tokens" and totals[key]["unknown_records"] == 0:
            require(accounting[key] == totals[key]["known_sum"], "aggregate usage differs")
    return totals


def audit_episode(folder, allowed):
    attempt, wrapper = read(folder / "attempt.json"), read(folder / "result.json")
    case, candidate = attempt["case"], attempt["candidate"]
    require(case in allowed and case["split"] in ("train", "optimizer_validation"), "case outside optimizer partition")
    text = candidate_text(candidate)
    require(hashlib.sha256(text.encode()).hexdigest() == attempt["policy_sha256"], "policy hash differs")
    native_path = folder / "episode"
    result = read(native_path / "result.json")
    process = read(folder / "process.json")
    require(not process["timed_out"] and process["exit_code"] in (0, 2), "episode process failed")
    require(wrapper["episode_result_sha256"] == sha(native_path / "result.json"), "native receipt changed")
    require(result["case"] == case and result["candidate"] == candidate, "native case/candidate differs")
    require(not result["provider_failed"] and not result["infrastructure_failed"], "native infrastructure fault")
    require(result["status"] in ("completed", "malformed", "timeout"), "unclassified native status")
    require(result["model_call_cap"] == 40 and result["budget_s"] == 900 and result["max_output_tokens"] == 8192, "native requested budget differs")
    for name, checksum in result["evidence_sha256"].items():
        path = (native_path / name).resolve()
        require(path.is_relative_to(native_path.resolve()) and sha(path) == checksum, "native evidence seal mismatch")
    original = (native_path / "native_prompt.txt").read_text(encoding="utf-8")
    require(sha(native_path / "native_prompt.txt") == result["native_prompt_sha256"], "native prompt hash differs")
    require((native_path / "prompt.txt").read_text(encoding="utf-8") == attach_policy(original, candidate), "policy replaced native prompt")
    require(sha(native_path / "prompt.txt") == result["prompt_sha256"], "augmented prompt hash differs")
    require(wrapper["accounting"] == result["accounting"] and wrapper["model_calls"] == result["model_calls"] <= 40, "wrapper accounting differs")
    require(wrapper["success"] == result["success"], "wrapper outcome differs")
    require(wrapper["public_trace"] == public_messages(native_path), "reflection trace differs from actual public messages")
    states = read(native_path / "final_state.json")
    success = any(s.get("success", False) for s in states)
    if case["task"] == "ActiveTrack":
        success = success or any(s["truncated"] and not s["lost"] for s in states)
    require(success == result["success"], "backend endpoint differs")
    tokens = audit_model_records(native_path / "arbitration", result["accounting"])
    return {"evaluation": folder.name, "case": case, "candidate": candidate,
            "policy_sha256": attempt["policy_sha256"], "result_sha256": sha(native_path / "result.json"),
            "wrapper_result_sha256": sha(folder / "result.json"), "process_sha256": sha(folder / "process.json"),
            "sealed_files": len(result["evidence_sha256"]), "success": success,
            "protocol_complete": result["status"] == "completed", "status": result["status"],
            "model_calls": result["model_calls"], "score": objective(wrapper), "tokens": tokens,
            "execution_s": result["execution_s"], "process_wall_s": process["wall_s"],
            "physical_completion_wall_s": None,
            "initial_identity": {k: result[k] for k in ("initial_scene_sha256", "initial_observation_sha256", "initial_images", "trajectory_sha256", "native_prompt_sha256")}}


def validation_rounds(rows, expected_cases, optimizer):
    selected = [r for r in rows if r["case"]["split"] == "optimizer_validation"]
    count = len(expected_cases)
    require(count == 10 and len(selected) == count * len(optimizer["candidates"]), "validation coverage/round count differs")
    rounds = []
    for index, candidate in enumerate(optimizer["candidates"]):
        block = selected[index * count:(index + 1) * count]
        require(all(r["candidate"] == candidate for r in block), "validation candidate order differs")
        require(sorted(r["case"]["id"] for r in block) == sorted(c["id"] for c in expected_cases), "validation missing/duplicate cases")
        score = sum(r["score"] for r in block) / count
        require(math.isclose(score, optimizer["val_aggregate_scores"][index], abs_tol=1e-12, rel_tol=0), "optimizer aggregate score differs")
        subscores = optimizer["val_subscores"][index]
        require(set(subscores) == {str(i) for i in range(count)}, "optimizer per-case coverage differs")
        for case_index, case in enumerate(expected_cases):
            r = next(r for r in block if r["case"] == case)
            require(math.isclose(r["score"], subscores[str(case_index)], abs_tol=1e-12, rel_tol=0), "optimizer per-case score differs")
        rounds.append({"candidate_index": index, "candidate": candidate, "score": score,
                       "successes": sum(r["success"] for r in block), "protocol_completions": sum(r["protocol_complete"] for r in block),
                       "model_calls": sum(r["model_calls"] for r in block), "tokens": add_totals([r["tokens"] for r in block]),
                       "execution_s": sum(r["execution_s"] for r in block), "rows": block})
    return rounds


def audit(freeze_path, run):
    frozen, old = validate(freeze_path)
    run = Path(run)
    termination = read(run / "termination.json")
    require(termination["status"] == "completed", "search incomplete; retain interruption instead of claiming completed comparison")
    require(read(run / "freeze.json") == frozen, "run freeze differs")
    allowed = [c for c in old["cases"] if c["split"] in ("train", "optimizer_validation")]
    folders = sorted((run / "evaluations").glob("eval_*"))
    require(len(folders) == termination["new_evaluations"] <= frozen["remaining_episode_evaluations"], "episode budget/count differs")
    require([p.name for p in folders] == [f"eval_{i:04d}" for i in range(1, len(folders) + 1)], "missing evaluation folder")
    rows = [audit_episode(p, allowed) for p in folders]
    prior_rows = [audit_episode(p, allowed) for p in sorted((ROOT / OLD_RUN / "evaluations").glob("eval_*"))]
    require(len(prior_rows) == frozen["prior"]["episodes"], "prior episode count differs")
    require(len(rows) + len(prior_rows) == termination["cumulative_evaluations"] <= 50, "cumulative episode cap exceeded")
    reflection = termination["reflection_accounting"]
    reflection_tokens = audit_model_records(run / "reflection", reflection)
    prior_termination = read(ROOT / OLD_RUN / "termination.json")
    prior_reflection = prior_termination["reflection_accounting"]
    prior_reflection_tokens = audit_model_records(ROOT / OLD_RUN / "reflection", prior_reflection)
    require(reflection["model_calls"] <= frozen["remaining_reflection_calls"], "new reflection cap exceeded")
    require(reflection["model_calls"] + prior_reflection["model_calls"] == termination["cumulative_reflection_calls"] <= 4, "cumulative reflection cap exceeded")
    rejected = sorted((run / "evaluations").glob("constraint_rejection_*.json"))
    require(len(rejected) == termination["constraint_rejections"], "constraint rejection count differs")
    for path in rejected:
        rejection = read(path)
        require(rejection["constraint_valid"] is False and rejection["new_robot_episodes"] == 0, "invalid rejection accounting")
        try:
            candidate_text(rejection["candidate"])
        except (ValueError, TypeError):
            pass
        else:
            raise ValueError("valid candidate mislabeled as constraint rejection")
    optimizer = read(run / "optimizer-result.json")
    val_cases = [c for c in old["cases"] if c["split"] == "optimizer_validation"]
    rounds = validation_rounds(rows, val_cases, optimizer)
    best_index = max(range(len(rounds)), key=lambda i: rounds[i]["score"])
    require(best_index == optimizer["best_idx"], "optimizer winner differs")
    require(read(run / "best-candidate.json") == rounds[best_index]["candidate"], "best-candidate artifact differs")
    require(rounds[0]["candidate"] == {"operating_policy": ""}, "baseline is not native")
    baseline, best = rounds[0], rounds[best_index]
    paired = []
    for case in val_cases:
        base_row = next(r for r in baseline["rows"] if r["case"] == case)
        best_row = next(r for r in best["rows"] if r["case"] == case)
        require(base_row["initial_identity"] == best_row["initial_identity"], "validation scenes or native context differ")
        paired.append({"task": case["task"], "native_success": base_row["success"], "candidate_success": best_row["success"],
                       "native_calls": base_row["model_calls"], "candidate_calls": best_row["model_calls"],
                       "environment_loss": base_row["success"] and not best_row["success"],
                       "protocol_loss": base_row["protocol_complete"] and not best_row["protocol_complete"]})
    gate = {"no_paired_new_failure": not any(p["environment_loss"] or p["protocol_loss"] for p in paired),
            "fewer_total_calls": best["model_calls"] < baseline["model_calls"]}
    cumulative_tokens = add_totals([r["tokens"] for r in prior_rows + rows] + [prior_reflection_tokens, reflection_tokens])
    return {"schema": "online-gepa-bounded-development-audit-v2", "complete": True,
            "freeze_sha256": frozen["sha256"], "auditor_sha256": sha(Path(__file__)),
            "termination_sha256": sha(run / "termination.json"), "optimizer_result_sha256": sha(run / "optimizer-result.json"),
            "new_episodes": len(rows), "cumulative_episodes": len(rows) + len(prior_rows),
            "new_reflection_calls": reflection["model_calls"], "cumulative_reflection_calls": termination["cumulative_reflection_calls"],
            "constraint_rejections": len(rejected), "rows": rows, "validation_rounds": rounds, "best_candidate_index": best_index,
            "paired_best_vs_native": paired, "gate": gate, "gate_passed": all(gate.values()),
            "new_reflection_tokens": reflection_tokens, "prior_reflection_tokens": prior_reflection_tokens,
            "cumulative_reported_tokens_excluding_preflight": cumulative_tokens,
            "cumulative_episode_model_calls": sum(r["model_calls"] for r in prior_rows + rows),
            "preflight_accounting": "two earlier native preflight episodes (11 calls, 139135 reported tokens) separate from 50 episode/4 reflection cap",
            "independent_test_result": False, "actual_cost_or_causal_speed_claim": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = audit(args.freeze, args.run)
    with Path(args.out).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({k: result[k] for k in ("complete", "new_episodes", "cumulative_episodes", "cumulative_reflection_calls", "best_candidate_index", "gate", "gate_passed")}))
