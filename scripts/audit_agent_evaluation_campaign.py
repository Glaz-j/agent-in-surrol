"""Independent formal-batch audit, including failed and interrupted attempts."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.agent_evaluation.transport import encode
from repro.agent_evaluation_campaign.design import build_cases, batches
from repro.agent_evaluation_campaign.runner import history
from repro.agent_evaluation_panels.attenuation import specification, transform
from repro.agent_evaluation_panels.language import ORIGINAL, REWRITES
from repro.paired.scene import sha256 as object_digest
from repro.repair.generation import _usage

FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def normalize_rewrite_context(common, original, rewritten):
    """Undo only the registered wording, including the card's repr quoting.

    Python repr switches quote delimiters when an instruction gains an
    apostrophe. A raw substring replacement leaves that formatting difference
    behind even when the restored instruction and all state are identical.
    """
    before = f"- task instruction (authoritative): {rewritten!r}"
    after = f"- task instruction (authoritative): {original!r}"
    lines = common.splitlines(keepends=True)
    check(sum(line.rstrip("\r\n") == before for line in lines) == 1,
          "rewritten authoritative instruction line differs")
    common = "".join(after + line[len(before):]
                     if line.rstrip("\r\n") == before else line
                     for line in lines)
    return common.replace(rewritten, original)


def totals(usages):
    return {key: {"known_sum": sum((u or {}).get(key) or 0 for u in usages),
                  "unknown_records": sum((u or {}).get(key) is None for u in usages)} for key in FIELDS}


def audit_requests(episode, case, prompt):
    receipts, meter_usage, raw_usage, roles, waits = [], [], [], {}, []
    recovered = preparations = invalid_usage = 0
    for directory in sorted((episode / "requests").glob("request_*")):
        claim_path = directory / "claim.json"
        if not claim_path.exists():
            # Frozen transport writes a claim before sending a request.
            preparations += 1
            continue
        claim = read(claim_path)
        index = len(receipts) + 1
        check(directory.name == f"request_{index:03d}" and claim["index"] == index, "request ordering")
        body = read(directory / "request.body")
        check(sha(directory / "request.body") == claim["request_sha256"], "request bytes changed")
        check(body["model"] == "gpt-6-astra" and body["reasoning_effort"] == claim["effort"] == case["effort"]
              and body["max_tokens"] == 8192 and not body.get("stream", False) and body.get("n", 1) == 1,
              "request configuration differs")
        allowed = ("policy_generation", "helper_generation") if case["method"] == "cap" else ("online",)
        check(claim["role"] in allowed, "unregistered request role")
        content = body["messages"][0]["content"]
        initial = content if isinstance(content, str) else "".join(p["text"] for p in content if p.get("type") == "text")
        check(prompt is not None and initial == prompt, "request prompt differs")
        record_path, response_path = directory / "record.json", directory / "response.body"
        record = read(record_path) if record_path.exists() else None
        response = None
        if response_path.exists():
            try:
                response = read(response_path)
            except (ValueError, UnicodeError):
                pass
        try:
            usage = _usage(response) if isinstance(response, dict) and isinstance(response.get("usage"), dict) else None
        except (ValueError, TypeError):
            check(record is None or record["status"] != "completed", "completed request has invalid provider usage")
            usage = None
            invalid_usage += 1
        if record is not None:
            check(all(record[k] == claim[k] for k in ("index", "role", "effort", "request_sha256")), "request claim differs")
            if response_path.exists():
                check(sha(response_path) == record.get("response_sha256"), "response bytes changed")
            check(record.get("usage") == usage, "raw provider usage mismatch")
            if record["status"] == "completed":
                check(record["http_status"] == 200 and isinstance(response, dict) and response.get("choices")
                      and response.get("model") == record["response_model"] == "gpt-6-astra", "completed request model/status")
            meter_usage.append(record.get("usage"))
            wall = record.get("wall_s")
            check(wall is None or (math.isfinite(wall) and wall >= 0), "invalid request duration")
            waits.append(wall)
        else:
            meter_usage.append(None)
            waits.append(None)
            recovered += usage is not None
        for value in (usage or {}).values():
            check(value is None or (type(value) is int and value >= 0), "invalid provider usage value")
        if usage and usage.get("input_tokens") is not None and usage.get("cached_input_tokens") is not None:
            check(usage["cached_input_tokens"] <= usage["input_tokens"], "cached input exceeds input")
        raw_usage.append(usage)
        roles[claim["role"]] = roles.get(claim["role"], 0) + 1
        receipts.append(record or claim)
    meter, measured = totals(meter_usage), totals(raw_usage)
    return {"requests": len(receipts), "roles": roles, "usage": measured, "meter_usage": meter,
            "request_wait_s": {"known_sum": sum(w for w in waits if w is not None), "unknown_records": sum(w is None for w in waits)},
            "recovered_usage_receipts": recovered, "unsubmitted_request_preparations": preparations,
            "invalid_usage_receipts": invalid_usage,
            "missing_request_records": sum(r.get("status") == "attempted" for r in receipts),
            "provider_error_records": sum(r.get("status") not in ("completed", "attempted") for r in receipts)}


def audit_episode(case, folder, listed):
    folder, episode = Path(folder), Path(folder) / "episode"
    check(read(folder / "claim.json") == case, "case claim differs")
    process = read(folder / "process.json")
    check(process == listed["process"], "process receipt differs")
    path = episode / "result.json"
    result = read(path) if path.exists() else None
    check((sha(path) if path.exists() else None) == listed["result_sha256"], "episode result differs")
    if result is not None:
        check(result["case"] == case and read(episode / "attempt.json")["case"] == case, "episode case differs")
        files = {p.relative_to(episode).as_posix() for p in episode.rglob("*") if p.is_file() and p != path}
        check(files == set(result["evidence_sha256"]), "unsealed episode files")
        for name, digest in result["evidence_sha256"].items():
            target = (episode / name).resolve()
            target.relative_to(episode.resolve())
            check(sha(target) == digest, "sealed evidence changed: " + name)
    prompt_path = episode / "prompt.txt"
    prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else None
    measured = audit_requests(episode, case, prompt)
    meter = measured["meter_usage"]
    dispatch_usage = {"client_attempts": measured["requests"], "known_total_tokens": meter["total_tokens"]["known_sum"],
                      "unknown_usage_attempts": meter["total_tokens"]["unknown_records"]}
    check(listed["accounting"] == dispatch_usage, "dispatcher request accounting differs")
    if result and "accounting" in result:
        accounting = result["accounting"]
        check(accounting["client_attempts"] == measured["requests"] and accounting["usage"] == meter
              and accounting["roles"] == measured["roles"], "episode model accounting differs")
        check(math.isclose(accounting["request_wall_s"], measured["request_wait_s"]["known_sum"], abs_tol=1e-7), "request wait sum differs")
    infrastructure = (process["exit_code"] != 0 or process["timed_out"] or result is None or
                      bool((result or {}).get("provider_failed") or (result or {}).get("host_error_type"))
                      or meter["total_tokens"]["unknown_records"] > 0)
    native_success, pairing, physical_identity = None, None, None
    exposure = None
    if result and (episode / "final_state.json").exists():
        states = read(episode / "final_state.json")
        verdict = lambda s: bool(s["success"] or (case["task"] == "ActiveTrack" and s["truncated"] and not s["lost"]))
        check(states and all(verdict(s) == result["success"] and s["step"] == result["env_steps"] for s in states), "native verdict differs")
        native_success = result["success"]
        actions = read(episode / "actions.json")
        check([a["step"] for a in actions] == list(range(result["env_steps"])), "missing physical actions")
        changed = exposed = 0
        spec = specification(case["task"], case["attenuation_gain"]) if case["condition"] == "attenuation" else None
        if spec:
            check(result["intervention"] == spec, "attenuation condition differs")
        for action in actions:
            expected = transform(action["requested"], action["step"], spec) if spec else np.asarray(action["requested"])
            check(np.array_equal(expected, action["applied"]), "physical action transform differs")
            if spec:
                active = spec["start_step"] <= action["step"] < spec["stop_step_exclusive"]
                altered = bool(np.any(expected != np.asarray(action["requested"])))
                check(active == action["window_active"] and altered == action["command_changed"], "attenuation exposure differs")
                exposed += active
                changed += altered
        if spec:
            check(result["changed_command_steps"] == changed and result["window_exposed_steps"] == exposed, "attenuation exposure total")
            exposure = {"changed_command_steps": changed, "window_exposed_steps": exposed}
    if result and "initial_scene_sha256" in result and prompt is not None:
        metadata = read(episode / "prompt_metadata.json")
        check(hashlib.sha256(prompt.encode()).hexdigest() == metadata["prompt_sha256"][case["method"]], "prompt identity differs")
        common = prompt[prompt.index("# Shared task scoring"):]
        check(hashlib.sha256(common.encode()).hexdigest() == result["common_context_sha256"], "shared context digest differs")
        card = read(episode / "card.json")
        check(card["task"] == case["task"] and card["seed"] == case["seed"], "initial card case differs")
        if case["condition"] == "rewrite":
            variant = case["language_variant"]
            original, rewritten = ORIGINAL[case["task"]], REWRITES[case["task"]][variant]
            check(result.get("language_intervention") == {"original": original, "rewritten": rewritten, "variant": variant,
                  "task_id_retained": True, "task_knowledge_and_goal_fields_retained": True}, "language intervention differs")
            check(card["task_language"] == rewritten and rewritten in common, "rewritten instruction missing")
            common = normalize_rewrite_context(common, original, rewritten)
        else:
            check(card["task_language"] == ORIGINAL[case["task"]], "unexpected instruction change")
        scene = read(episode / "host_diagnostics/scene.json")
        observation = read(episode / "host_diagnostics/observation.json")
        trajectory = read(episode / "host_diagnostics/trajectory.json")
        check(object_digest(scene) == result["initial_scene_sha256"] and object_digest(observation) == result["initial_observation_sha256"]
              and (object_digest(trajectory) if trajectory is not None else None) == result["trajectory_sha256"], "initial diagnostic digest differs")
        for item in result["initial_images"]:
            image_path = episode / "card" / card["images"][item["name"]].replace("\\", "/").split("/")[-1]
            check(sha(image_path) == item["sha256"], "initial image digest differs")
        check(set(card["images"]) == {item["name"] for item in result["initial_images"]}, "missing initial images")
        pairing = {k: result[k] for k in ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images")}
        pairing.update(normalized_common_context_sha256=hashlib.sha256(common.encode()).hexdigest(),
                       runtime_sha256=sha(episode / "runtime_environment.json"))
        physical_identity = object_digest({"scene": {k: v for k, v in scene.items() if k != "seed"}, "observation": observation,
            "trajectory": {k: v for k, v in trajectory.items() if k != "trajectory_seed"} if trajectory else None})
    if not infrastructure:
        check(result is not None and pairing is not None and native_success is not None, "completed attempt lacks evidence")
        check(not measured["missing_request_records"] and not measured["unsubmitted_request_preparations"]
              and not measured["provider_error_records"], "completed episode contains an incomplete request")
    timing = (result or {}).get("timing", {})
    for key in ("environment_verdict_time_s", "protocol_return_time_s"):
        value = timing.get(key)
        check(value is None or (math.isfinite(value) and value >= 0), "invalid completion timing")
    return {"case": case, "native_success": native_success, "infrastructure_failure": infrastructure,
            "status": (result or {}).get("status", "missing_result"), "episode_evidence_complete": result is not None,
            "env_steps": (result or {}).get("env_steps"), "timing": timing, "process": process,
            "pairing": pairing, "physical_initial_identity": physical_identity, "exposure": exposure,
            "explicit_think_actions": (result or {}).get("explicit_think_actions"),
            "result_sha256": listed["result_sha256"], **measured}


def audit_batch(protocol_path, run, batch_index):
    plan, run = read(protocol_path), Path(run).absolute()
    check(hashlib.sha256(encode({k: v for k, v in plan.items() if k != "sha256"})).hexdigest() == plan["sha256"], "protocol digest")
    check(read(run / "protocol.json") == plan, "run protocol differs")
    check(plan["cases"] == build_cases(plan["seeds"], plan["selected_attenuation_gain"], schedule_seed=plan["schedule_seed"])
          and plan["batches"] == batches(plan["cases"]), "formal matrix differs")
    check(0 <= batch_index < len(plan["batches"]), "batch outside protocol")
    batch = plan["batches"][batch_index]
    segments, listed_rows = history(run, batch, plan)
    check(segments, "no terminal dispatch to audit")
    rows, parity, cost_before = [], {}, 0
    for segment in segments:
        summary = segment["summary"]
        before = len(rows)
        for listed in summary["rows"]:
            case = plan["cases"][listed["index"]]
            row = audit_episode(case, run / batch["id"] / case["id"], listed)
            if row["pairing"] is not None:
                key = case["task"], case["seed"]
                check(parity.setdefault(key, row["pairing"]) == row["pairing"], "paired information/state/runtime differs")
            rows.append(row)
        subtotal = sum(r["meter_usage"]["total_tokens"]["known_sum"] for r in rows[before:])
        cost_before += subtotal
        check(summary["dispatch_known_tokens"] == subtotal and summary["batch_known_tokens"] == cost_before, "dispatch token totals differ")
        check(summary["attempted_batch_total"] == len(rows) and summary["unattempted_indices"] == batch["indices"][len(rows):], "missing attempt accounting")
        check(summary["batch_attempted_in_full"] == (len(rows) == len(batch["indices"])), "completion flag differs")
    complete = len(rows) == len(batch["indices"])
    return {"schema": "surrol-agent-evaluation-batch-audit-v1", "protocol_sha256": plan["sha256"],
            "batch_id": batch["id"], "batch_index": batch_index, "panel": batch["panel"],
            "planned": len(batch["indices"]), "attempted": len(rows), "attempted_in_full": complete,
            "native_successes": sum(r["native_success"] is True for r in rows),
            "unknown_native_verdicts": sum(r["native_success"] is None for r in rows),
            "infrastructure_failures": sum(r["infrastructure_failure"] for r in rows),
            "requests": sum(r["requests"] for r in rows), "rows": rows,
            "terminal_dispatch_digests": [s["digest"] for s in segments],
            "reported_campaign_known_tokens": segments[-1]["summary"]["campaign_known_tokens"],
            "reported_campaign_client_requests": segments[-1]["summary"]["campaign_client_requests"],
            "auditor_sha256": sha(__file__), "cross_batch_pairing_requires_aggregate_audit": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--batch-index", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = audit_batch(args.protocol, args.run, args.batch_index)
    with args.out.open("xb") as stream:
        stream.write(encode(report))
    print(json.dumps({k: report[k] for k in ("batch_id", "attempted", "native_successes", "infrastructure_failures")}))
