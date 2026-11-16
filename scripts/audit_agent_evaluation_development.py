"""Recompute completed development receipts, costs, initial-state parity and seals."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.repair.generation import _usage


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit(protocol_path, run):
    protocol, run = read(protocol_path), Path(run).absolute()
    check(hashlib.sha256(encode({k: v for k, v in protocol.items() if k != "sha256"})).hexdigest() == protocol["sha256"], "protocol digest")
    check(read(run / "protocol.json") == protocol, "run protocol differs")
    summary = read(run / "summary.json")
    check(summary["protocol_sha256"] == protocol["sha256"], "summary protocol differs")
    check(summary["attempted"] == len(summary["rows"]) == len(protocol["cases"]), "development slice incomplete")
    rows, request_count, total_tokens = [], 0, 0
    parity = {}
    for case, listed in zip(protocol["cases"], summary["rows"]):
        folder = run / case["id"]
        episode = folder / "episode"
        check(read(folder / "claim.json") == listed["case"] == case, "case differs")
        process = read(folder / "process.json")
        check(process == listed["process"] and process["exit_code"] == 0 and not process["timed_out"], "process incomplete")
        result = read(episode / "result.json")
        check(result == listed["result"] and sha(episode / "result.json") == listed["result_sha256"], "result identity")
        check(result["case"] == case and result["host_error_type"] is None and not result["provider_failed"], "host/provider failure")
        for name, expected in result["evidence_sha256"].items():
            path = (episode / name).resolve()
            path.relative_to(episode.resolve())
            check(sha(path) == expected, "episode evidence changed: " + name)
        check({p.relative_to(episode).as_posix() for p in episode.rglob("*") if p.is_file() and p != episode / "result.json"}
              == set(result["evidence_sha256"]), "unsealed episode files")
        final_state = read(episode / "final_state.json")
        def verdict(state):
            return state["success"] or (case["task"] == "ActiveTrack" and state["truncated"] and not state["lost"])
        check(all(verdict(s) == result["success"] and s["step"] == result["env_steps"] for s in final_state), "environment verdict mismatch")
        prompt = (episode / "prompt.txt").read_text(encoding="utf-8")
        metadata = read(episode / "prompt_metadata.json")
        check(hashlib.sha256(prompt.encode()).hexdigest() == metadata["prompt_sha256"][case["method"]], "prompt identity")
        common = prompt[prompt.index("# Shared task scoring"):]
        check(hashlib.sha256(common.encode()).hexdigest() == result["common_context_sha256"], "shared information digest")
        scene = (result["initial_scene_sha256"], result["initial_observation_sha256"], result["trajectory_sha256"], result["initial_images"])
        runtime = read(episode / "runtime_environment.json")
        group = (case["task"], case["seed"], case["condition"])
        first_scene, first_context, first_runtime = parity.setdefault(group, (scene, common, runtime))
        check(scene == first_scene and common == first_context and runtime == first_runtime, "cross-method scene/information/runtime parity")
        records = []
        requests = sorted((episode / "requests").glob("request_*"))
        for index, request in enumerate(requests, 1):
            record = read(request / "record.json")
            claim = read(request / "claim.json")
            body = read(request / "request.body")
            response = read(request / "response.body")
            check(record["index"] == index and record["status"] == "completed" and record["http_status"] == 200, "request status")
            check(all(claim[k] == record[k] for k in ("index", "role", "effort", "request_sha256")), "request claim")
            check(sha(request / "request.body") == record["request_sha256"] and sha(request / "response.body") == record["response_sha256"], "request/response identity")
            check(body["model"] == response["model"] == record["response_model"] == "gpt-6-astra", "model mismatch")
            check(body["reasoning_effort"] == record["effort"] == case["effort"] and body["max_tokens"] == 8192, "generation configuration")
            check(record["usage"] == _usage(response), "raw provider usage mismatch")
            initial = body["messages"][0]["content"]
            initial_text = initial if isinstance(initial, str) else "".join(p["text"] for p in initial if p.get("type") == "text")
            check(initial_text == prompt, "request did not receive frozen prompt")
            records.append(record)
        accounting = result["accounting"]
        check(accounting["client_attempts"] == len(records), "attempt count")
        totals = {}
        for field, expected in accounting["usage"].items():
            values = [r["usage"][field] for r in records]
            measured = {"known_sum": sum(v for v in values if v is not None), "unknown_records": sum(v is None for v in values)}
            check(measured == expected, "aggregate usage mismatch")
            totals[field] = measured
        roles = {role: sum(r["role"] == role for r in records) for role in {r["role"] for r in records}}
        check(roles == accounting["roles"], "missing helper requests")
        receipt_totals = {"client_attempts": len(records), "known_total_tokens": totals["total_tokens"]["known_sum"],
                          "unknown_usage_attempts": totals["total_tokens"]["unknown_records"]}
        check(listed["receipt_accounting"] == receipt_totals, "dispatcher accounting mismatch")
        request_count += len(records)
        total_tokens += totals["total_tokens"]["known_sum"]
        rows.append({"method": case["method"], "task": case["task"], "seed": case["seed"], "effort": case["effort"],
            "success": result["success"], "status": result["status"], "requests": len(records), "roles": roles,
            "usage": totals, "timing": result["timing"], "env_steps": result["env_steps"],
            "explicit_think_actions": result.get("explicit_think_actions"),
            "result_sha256": sha(episode / "result.json"), "sealed_episode_files": len(result["evidence_sha256"])})
    check(request_count == summary["client_requests"] and total_tokens == summary["known_total_tokens"], "phase totals")
    return {"schema": "surrol-agent-evaluation-development-audit-v1", "protocol_sha256": protocol["sha256"],
            "summary_sha256": sha(run / "summary.json"), "auditor_sha256": sha(__file__),
            "completed_episodes": len(rows), "requests": request_count, "total_tokens": total_tokens,
            "initial_state_information_runtime_parity": True, "formal_test_instances_exposed": 0,
            "rows": rows, "ranking_claim": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.protocol, args.run)
    with args.out.open("xb") as stream:
        stream.write(encode(result))
    print(json.dumps(result, ensure_ascii=False))
