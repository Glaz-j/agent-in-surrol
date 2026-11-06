"""Independent artifact-only audit of frozen-response evaluation.

Only standard-library artifact readers and the shared tracking metric are used.
No runner, simulator, model client or machine environment is needed for an archive.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from scripts.report_astra_suite import tracking_quality

TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve", "PegTransfer", "NeedleRegrasp",
         "BiPegTransfer", "ECMReach", "MisOrient", "StaticTrack", "ActiveTrack")
TOKENS = ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_output_tokens", "total_tokens")
MODEL = "IN_MEMORY_RECORDED_RESPONSES"
INITIAL = ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, *, lines=False):
    text = path.read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()] if lines else json.loads(text)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, label):
    need(type(value) is int and value >= 0, f"invalid {label}")
    return value


def audit_bundle(bundle):
    need(bundle.get("schema") == "pyrua-surrol-offline-bundle-v1", "unsupported bundle schema")
    need(digest({k: v for k, v in bundle.items() if k != "bundle_sha256"}) == bundle["bundle_sha256"],
         "bundle checksum mismatch")
    manifest, checked = bundle["source_manifest"], bundle["source_audit"]
    need(digest(manifest["identity"]) == manifest["identity_sha256"], "source manifest checksum mismatch")
    need(digest(checked) == bundle["source_audit_sha256"], "source audit checksum mismatch")
    need(manifest["identity"]["config"]["fake"] is False and checked["fake"] is False,
         "fake source is forbidden")
    expected = {(task, 0, interface) for task in TASKS for interface in ("cells", "primitive_tools")}
    source_plan = manifest["identity"]["planned_cells"]
    config = manifest["identity"]["config"]
    need(len(source_plan) == 20 and {(c["task"], c["seed"], c["interface"]) for c in source_plan} == expected,
         "source must contain the full ten-task seed-zero paired cohort")
    need(checked["manifest_sha256"] == manifest["identity_sha256"] and checked["complete_valid"] is True
         and checked["valid_episodes"] == 20 and checked["verified_pairs"] == 10,
         "source campaign lacks complete independent audit")
    rows = checked["episodes"]
    need(len(rows) == 20 and {(r["task"], r["seed"], r["interface"]) for r in rows} == expected,
         "source audit cohort mismatch")
    need(all(r["valid"] is True and type(r["success"]) is bool for r in rows), "invalid source audit row")
    need(all(r["cell_id"] == f"{r['task']}_s0_{r['interface']}" for r in rows), "source audit cell identity mismatch")
    by_cell = {r["cell_id"]: r for r in rows}
    need(all(by_cell[f"{task}_s0_cells"]["pair_evidence"] == by_cell[f"{task}_s0_primitive_tools"]["pair_evidence"]
             for task in TASKS), "source paired initial evidence differs")
    need(set(bundle["policies"]) == set(TASKS), "bundle omitted a task, including a failed source")
    source_cells = {c["cell_id"]: c for c in source_plan}
    for task, policy in bundle["policies"].items():
        cell_id = f"{task}_s0_cells"
        need((policy["task"], policy["source_seed"], policy["source_cell_id"]) == (task, 0, cell_id),
             "source policy selection changed")
        row = by_cell[cell_id]
        need(policy["source_status"] == row["status"]
             and policy["source_environment_success"] is row["success"], "source outcome mismatch")
        need(policy["source_evidence_sha256"] == row["evidence_sha256"]
             and policy["source_pair_evidence"] == row["pair_evidence"], "source evidence mismatch")
        need(policy["response_sequence_sha256"] == digest(policy["responses"]), "response sequence hash mismatch")
        need(len(policy["responses"]) == integer(row["counts"]["successful_model_replies"], "source replies"),
             "frozen sequence omitted source assistant replies")
        need(all(r.get("role") == "assistant" for r in policy["responses"]), "non-assistant frozen response")
        # Every frozen response must occur in order in the original message fingerprint list.
        remaining = iter(policy["source_message_sha256"])
        need(all(any(h == digest(message) for h in remaining) for message in policy["responses"]),
             "frozen response absent from source message fingerprints")
        execution = policy["execution"]
        cell = source_cells[cell_id]
        need(execution["max_episode_steps"] == (500 if task == "ActiveTrack" else 50), "source horizon mismatch")
        need(execution["tool_choice"] == "required" and execution["nudges"] == 0, "source execution protocol drift")
        expected_execution = {"feedback": config["feedback"], "images": config["images"],
                              "model_reply_budget": config["model_reply_budget"],
                              "max_episode_steps": cell["max_episode_steps"], "online_budget_s": cell["budget_s"],
                              "tool_choice": config["tool_choice"], "nudges": config["nudges"]}
        need(execution == expected_execution, "policy execution differs from audited source configuration")
        expected_budget = config["bimanual_budget_s"] if task in ("NeedleRegrasp", "BiPegTransfer") else config["budget_s"]
        need(cell["budget_s"] == expected_budget, "source plan budget contradicts configuration")
        cost = policy["source_development_cost"]
        need(cost["tokens"] == row["tokens"] and cost["counts"] == row["counts"], "source policy cost mismatch")
    costs = bundle["source_development_cost"]
    need(costs["selected_cells"] == checked["interfaces"]["cells"]
         and costs["full_pilot_by_interface"] == checked["interfaces"], "source cost snapshot differs from audit")
    for interface, totals in checked["interfaces"].items():
        selected = [r for r in rows if r["interface"] == interface]
        for kind in ("tokens", "counts"):
            for key, value in totals[kind].items():
                need(value == sum(integer(r[kind][key], f"source {kind}.{key}") for r in selected),
                     f"source {interface} {kind}.{key} total mismatch")
    need(bundle["source_environment_successes"] == sum(p["source_environment_success"] for p in bundle["policies"].values()),
         "source success tally mismatch")
    need(bundle["source_status_counts"] == dict(Counter(p["source_status"] for p in bundle["policies"].values())),
         "source status tally mismatch")


def initial_evidence(folder, result, load):
    evidence = {}
    for name, key in (("scene", INITIAL[0]), ("observation", INITIAL[1]), ("trajectory", INITIAL[2])):
        value = load(f"host_diagnostics/{name}.json")
        measured = digest(value) if value is not None else None
        need(measured == result[key], f"initial {name} hash mismatch")
        need(value is not None or name == "trajectory", f"missing initial {name}")
        evidence[key] = measured
        if name == "trajectory" and result["task"] == "ActiveTrack":
            need(isinstance(value, dict) and value["trajectory_seed"] == result["seed"], "trajectory seed mismatch")
    images = []
    ordered = []
    for name, location in load("card.json")["images"].items():
        basename = location.replace("\\", "/").rsplit("/", 1)[-1]
        need(basename not in ("", ".", ".."), "invalid card image name")
        measured = file_hash(folder / "card" / basename)
        images.append({"name": name, "sha256": measured})
        ordered.append(measured)
    images.sort(key=lambda item: item["name"])
    need(images == result["initial_images"], "initial image hash mismatch")
    evidence["initial_images"] = images
    return evidence, ordered


def audit_episode(root, cell, manifest, bundle):
    folder = root / cell["cell_id"]
    row = {**cell, "valid": False, "success": None, "terminal": False, "status": "missing",
           "errors": [], "evidence_sha256": {}}
    def load(name, lines=False):
        path = folder / name
        row["evidence_sha256"][name] = file_hash(path)
        return read(path, lines=lines)
    try:
        execution = load("execution.json")
        need(execution["cell_id"] == cell["cell_id"] and execution["manifest_sha256"] == manifest["identity_sha256"]
             and execution["bundle_sha256"] == bundle["bundle_sha256"], "execution identity mismatch")
        need(type(execution["exit_code"]) is int and type(execution["timed_out"]) is bool, "invalid execution terminal")
        row["terminal"] = True
        if execution["timed_out"]:
            row["status"] = "outer_timeout"
            row["errors"].append("outer timeout supplies no verified environment verdict")
            return row
        need(execution["exit_code"] == 0, "worker infrastructure failure")
        result = load("result.json")
        policy = bundle["policies"][cell["task"]]
        need(result["schema"] == "pyrua-surrol-offline-episode-v1", "unsupported episode schema")
        for key in ("task", "seed", "source_cell_id", "development_stratum", "max_episode_steps", "offline_budget_s"):
            need(result[key] == cell[key], f"result {key} differs from frozen plan")
        need(result["split"] == "development" and result["bundle_sha256"] == bundle["bundle_sha256"], "result bundle/split mismatch")
        need(result["response_sequence_sha256"] == policy["response_sequence_sha256"], "result frozen sequence mismatch")
        need(result["online_source_budget_s"] == policy["execution"]["online_budget_s"], "source budget mismatch")
        need(result["source_development_cost_ref"] == "bundle.source_development_cost"
             and "source_development_cost" not in result, "episode duplicates source cost")
        need(result["status"] in ("completed", "timeout", "malformed") and not result["error"], "invalid native terminal")
        need(type(result["environment_success"]) is bool, "environment verdict is not boolean")
        for key in ("evaluation_model_calls", "evaluation_tokens", "network_requests"):
            need(integer(result[key], key) == 0, f"nonzero {key}")
        protocol = load("protocol.json")
        need(protocol == result["protocol"] and protocol["schema"] == "pyrua-surrol-offline-protocol-v1",
             "protocol snapshot differs")
        expected = dict(task=cell["task"], seed=cell["seed"], bundle_sha256=bundle["bundle_sha256"],
                        response_sequence_sha256=policy["response_sequence_sha256"],
                        transport="in_memory_recorded_responses", model=MODEL, retries=0, max_turns=None, max_tokens=8192,
                        offline_budget_s=cell["offline_budget_s"], source_online_budget_s=policy["execution"]["online_budget_s"],
                        max_episode_steps=cell["max_episode_steps"])
        expected.update({k: policy["execution"][k] for k in ("tool_choice", "nudges", "feedback", "images")})
        need(all(k in protocol and protocol[k] == v for k, v in expected.items()), "offline protocol differs from source/plan")
        generation = load("native_replay/generation.json")
        need(generation == result["native_dispatch"] and generation["status"] == result["status"], "native generation differs")
        need(generation["model"] == MODEL and generation["models"] == [MODEL], "native dispatch uses a provider model")
        for key in TOKENS:
            need(integer(generation[key], key) == 0, "native dispatch reports model tokens")
        options = generation["options"]
        for key in ("model", "max_turns", "max_tokens", "tool_choice", "nudges", "retries"):
            need(key in options and options[key] == expected[key], f"native option drift: {key}")
        dispatch = load("dispatch.jsonl", True)
        consumed = integer(result["recorded_responses_consumed"], "consumed responses")
        need(result["recorded_responses_available"] == len(policy["responses"]) and consumed <= len(policy["responses"]),
             "available/consumed response count mismatch")
        need([d["index"] for d in dispatch] == list(range(1, consumed + 1)), "dispatch index/count mismatch")
        for i, entry in enumerate(dispatch):
            need(entry["source_response_sha256"] == digest(policy["responses"][i]), "dispatch response hash mismatch")
            need(entry["usage"] == {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}, "dispatch usage is not zero")
        messages = load("native_replay/messages.json")
        events = load("native_replay/openai_events.jsonl", True)
        assistants = [m for m in messages if m.get("role") == "assistant"]
        need(assistants == policy["responses"][:consumed], "native assistant sequence differs from frozen prefix")
        requests = [e for e in events if e["type"] == "request"]
        replies = [e for e in events if e["type"] == "assistant"]
        need(generation["requests"] == len(requests) == len(replies) == len(assistants) == consumed,
             "native logical dispatch counts disagree")
        need(all(e["status_code"] == 200 and e["ok"] is True for e in requests), "non-memory/failing request event")
        need(all(e["usage"] == {"prompt": 0, "completion": 0, "cached": 0, "reasoning": 0} for e in replies),
             "native event reports model tokens")
        calls = [c for m in assistants for c in m.get("tool_calls") or []]
        need(dict(Counter((c.get("function") or {}).get("name") or "" for c in calls)) == generation["tool_calls"],
             "native requested tool counts differ")
        need([c["id"] for c in calls] == [m["tool_call_id"] for m in messages if m.get("role") == "tool"]
             == [e["call_id"] for e in events if e["type"] == "tool"], "tool transcript/event IDs differ")
        turns, ledger = load("tool_turns.json"), load("calls.jsonl", True)
        need([r["index"] for r in ledger] == list(range(len(ledger))), "ledger indices differ")
        need(len(ledger) == result["primitive_calls"], "primitive count differs")
        need(all(type(r["stateful"]) is bool for r in ledger), "invalid ledger stateful marker")
        need(sum(r["stateful"] for r in ledger) == result["stateful_primitive_calls"], "stateful count differs")
        steps = integer(result["env_steps"], "environment steps")
        need(steps <= cell["max_episode_steps"], "environment horizon exceeded")
        need(sum(integer(r.get("env_steps") or 0, "ledger steps") for r in ledger) == steps,
             "ledger step sum differs")
        need(sum(integer(t.get("env_steps") or 0, "turn steps") for t in turns) == steps, "tool turn step sum differs")
        need(len(turns) == generation["turns"], "native tool turn count differs")
        need([t["index"] for t in turns] == list(range(len(turns))), "tool turn indices differ")
        need(sum(t["tool"] != "finish" for t in turns) == result["interface_calls_executed"]
             and sum(t["tool"] == "finish" for t in turns) == result["finish_calls_executed"], "executed tool counts differ")
        finish = result.get("finish")
        need(finish is None or isinstance(finish, dict), "invalid native finish")
        if finish is not None:
            need(any(t["tool"] == "finish" for t in turns), "native finish lacks an executed finish turn")
        if consumed < len(policy["responses"]):
            no_tools_stop = bool(assistants and not assistants[-1].get("tool_calls") and protocol["nudges"] == 0)
            need(finish is not None or result["status"] in ("timeout", "malformed") or no_tools_stop,
                 "unexplained truncation of frozen response sequence")
        if cell["task"] == "ActiveTrack" and result["environment_success"]:
            need(steps == 500, "ActiveTrack success without 500-step survival")
        initial, initial_image_hashes = initial_evidence(folder, result, load)
        if cell["seed"] == 0:
            need(all(initial[k] == policy["source_pair_evidence"][k] for k in INITIAL), "source-seed initial state differs")
        need(messages and messages[0].get("role") == "user", "missing replay initial message")
        content = messages[0]["content"]
        prompt = (folder / "replay_prompt.txt").read_text(encoding="utf-8")
        row["evidence_sha256"]["replay_prompt.txt"] = file_hash(folder / "replay_prompt.txt")
        if isinstance(content, str):
            need(content == prompt, "replay initial prompt differs")
        else:
            need(isinstance(content, list) and content and content[0] == {"type": "text", "text": prompt}
                 and all(part.get("type") == "image_ref" for part in content[1:]), "replay initial prompt differs")
        sent_images = [] if isinstance(content, str) else [part["image_ref"] for part in content if part.get("type") == "image_ref"]
        hashes = [file_hash(folder / "native_replay/images" / ref.replace("\\", "/").rsplit("/", 1)[-1]) for ref in sent_images]
        need(hashes == initial_image_hashes, "replay initial image bytes differ")
        need(type(result["wall_s"]) in (int, float) and math.isfinite(result["wall_s"]) and result["wall_s"] >= 0,
             "invalid wall time")
        row.update(valid=True, success=result["environment_success"], status=result["status"], initial_evidence=initial,
                   recorded_dispatches=consumed, primitive_calls=len(ledger), stateful_primitive_calls=result["stateful_primitive_calls"],
                   env_steps=steps, wall_s=result["wall_s"], evaluation_model_calls=0, evaluation_tokens=0, network_requests=0)
        if cell["task"] == "ActiveTrack":
            row["tracking_quality"] = tracking_quality(ledger, steps)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        row["status"] = "incomplete_or_invalid"
        row["errors"].append(str(exc))
    return row


def aggregate(rows):
    valid = [r for r in rows if r["valid"]]
    return dict(planned=len(rows), valid=len(valid), successes=sum(r["success"] for r in valid),
                success_fraction_planned=sum(r["success"] for r in valid) / len(rows) if rows else None,
                statuses=dict(Counter(r["status"] for r in rows)),
                recorded_dispatches=sum(r["recorded_dispatches"] for r in valid),
                env_steps=sum(r["env_steps"] for r in valid), wall_s_valid=sum(r["wall_s"] for r in valid))


def audit(root):
    root = Path(root)
    manifest = read(root / "manifest.json")
    need(manifest["schema"] == "pyrua-surrol-offline-suite-v1", "unsupported suite schema")
    identity = manifest["identity"]
    need(digest(identity) == manifest["identity_sha256"], "manifest checksum mismatch")
    bundle_path = root / "source_bundle.json"
    need(file_hash(bundle_path) == identity["bundle_file_sha256"], "bundle file bytes differ from plan")
    bundle = read(bundle_path)
    audit_bundle(bundle)
    need(identity["bundle_sha256"] == bundle["bundle_sha256"] and identity["implementation"] == bundle["implementation"],
         "frozen implementation/bundle identity differs")
    plan, config = identity["planned_cells"], identity["config"]
    need(config["development_only"] is True and config["jobs"] == 1
         and config["scheduling"] == "task_seed_serial", "unreviewed development protocol")
    need(math.isfinite(config["offline_budget_s"]) and config["offline_budget_s"] > 0
         and math.isfinite(config["outer_grace_s"]) and config["outer_grace_s"] > 0, "invalid offline time budget")
    need(plan and len({(c["task"], c["seed"]) for c in plan}) == len(plan), "empty/duplicate evaluation plan")
    for cell in plan:
        task, seed = cell["task"], cell["seed"]
        need(task in TASKS and type(seed) is int and 0 <= seed < 40, "evaluation outside development seeds 0-39")
        need(cell["cell_id"] == f"{task}_s{seed}" and cell["source_cell_id"] == f"{task}_s0_cells", "planned source/path differs")
        need(cell["development_stratum"] == ("seen_source_seed" if seed == 0 else "other_development_seed"), "development stratum differs")
        need(cell["max_episode_steps"] == (500 if task == "ActiveTrack" else 50), "planned native horizon differs")
        need(cell["offline_budget_s"] == config["offline_budget_s"]
             and cell["outer_timeout_s"] == config["offline_budget_s"] + config["outer_grace_s"], "planned budget contradicts config")
    rows = [audit_episode(root, cell, manifest, bundle) for cell in plan]
    complete = all(r["valid"] for r in rows)
    strata = {}
    for name in ("seen_source_seed", "other_development_seed"):
        selected = [r for r in rows if r["development_stratum"] == name]
        strata[name] = {**aggregate(selected),
                        "goal_tasks": aggregate([r for r in selected if r["task"] != "ActiveTrack"]),
                        "active_track_survival": aggregate([r for r in selected if r["task"] == "ActiveTrack"]),
                        "active_track_quality": [dict(seed=r["seed"], **r["tracking_quality"])
                                                 for r in selected if r["valid"] and r["task"] == "ActiveTrack"],
                        "tasks": {task: aggregate([r for r in selected if r["task"] == task])
                                  for task in sorted({r["task"] for r in selected})}}
    return dict(schema="pyrua-surrol-offline-independent-audit-v1", complete_valid=complete,
                result_status="complete_valid" if complete else "partial_or_invalid",
                manifest_sha256=manifest["identity_sha256"], bundle_sha256=bundle["bundle_sha256"],
                planned_episodes=len(plan), valid_episodes=sum(r["valid"] for r in rows),
                terminal_episodes=sum(r["terminal"] for r in rows), strata=strata, episodes=rows,
                source_development_cost=bundle["source_development_cost"],
                evaluation_cost={"verified_episodes": sum(r["valid"] for r in rows),
                                 "unverified_episodes": sum(not r["valid"] for r in rows),
                                 "model_calls": 0 if complete else None, "tokens": 0 if complete else None,
                                 "network_requests": 0 if complete else None,
                                 "verified_model_calls": 0, "verified_tokens": 0, "verified_network_requests": 0,
                                 "verified_in_memory_dispatches": sum(r.get("recorded_dispatches", 0) for r in rows)},
                notes=["Fixed response baseline, not RSI or optimization. All ten seed-zero source policies are retained regardless of outcome.",
                       "Source development cost is reported once per bundle, never multiplied by evaluation episodes; dollars remain unknown without a tariff.",
                       "Zero evaluation API use is supported by the frozen in-memory implementation protocol and mutually consistent dispatch/native logs; this is not independent OS-level packet capture.",
                       "Native request counters are in-memory logical dispatches, not HTTP requests or model calls.",
                       "Missing/invalid/outer-timeout episodes remain in the planned denominator and provide no verified environment verdict or complete cost accounting.",
                       "Source seed zero and other development seeds are separate; neither is an untouched held-out policy test.",
                       "Goal success and ActiveTrack 500-step survival are separate metrics. Offline wall time excludes the source model latency.",
                       "Source provenance is retained in the frozen independent audit snapshot; this report does not reconnect to a provider or assume archived source paths still exist."])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args(argv)
    root, out = args.suite.resolve(), args.out.resolve()
    if out == root or root in out.parents:
        parser.error("report must be outside the read-only source suite")
    try:
        result = audit(root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    if not result["complete_valid"] and not args.allow_partial:
        parser.error("refusing final report: evidence is incomplete or inconsistent")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("result_status", "planned_episodes", "valid_episodes", "evaluation_cost")}))


if __name__ == "__main__":
    main()
