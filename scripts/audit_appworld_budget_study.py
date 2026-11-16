"""Read-only audit of a complete frozen AppWorld budget study; no re-execution."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.appworld_online.episode import prompt, usage_totals, write
from repro.repair.generation import _usage


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def total(rows, key):
    values = [row[key] for row in rows]
    return sum(values) if all(value is not None for value in values) else None


def audit(protocol_path, run):
    protocol, progress = read(protocol_path), read(run / "progress.json")
    require(progress["protocol_sha256"] == sha(protocol_path), "Protocol identity changed")
    require(progress["status"] == "finished_pending_audit", "Full frozen study has not finished")
    require(len(progress["completed"]) == len(protocol["cases"]) == protocol["max_episodes"], "Missing cases")
    rows, first_requests, identities, seals = [], {}, {}, 0
    for index, (case, receipt) in enumerate(zip(protocol["cases"], progress["completed"])):
        folder = run / f"case-{index:02d}"
        result = read(folder / "result.json")
        require(receipt["index"] == index and receipt["case"] == result["config"] == case,
                "Case identity differs")
        require(receipt["fault"] is None and receipt["result_sha256"] == sha(folder / "result.json"),
                "Fault or changed result")
        require(read(folder / "implementation.json") == protocol["implementation"], "Frozen implementation differs")
        for name, checksum in result["evidence_sha256"].items():
            path = (folder / name).resolve()
            require(path.is_relative_to(folder.resolve()) and sha(path) == checksum, "Evidence seal differs")
            seals += 1
        require(not result["provider_failed"] and not result["infrastructure_failed"], "Infrastructure fault")
        initial = read(folder / "initial.json")
        require(initial["ground_truth_loaded"] is False and initial["task_declared_complete"] is False,
                "Execution permissions or initial termination differ")
        require(set(initial["context"]) == {"instruction", "supervisor", "app_descriptions", "bootstrap_api_docs"},
                "Unexpected context fields")
        require(set(initial["context"]["bootstrap_api_docs"]) == {"api_docs", "supervisor"},
                "Unexpected bootstrap knowledge")
        for name, checksum in initial["initial_input_sha256"].items():
            require(protocol["selected_data_sha256"][name] == checksum, "Initial data differs from freeze")
        require(result["initial_input_sha256"] == initial["initial_input_sha256"], "Initial receipt differs")
        expected_prompt = prompt(initial["context"], case).encode()
        require((folder / "prompt.txt").read_bytes() == expected_prompt and
                result["prompt_sha256"] == hashlib.sha256(expected_prompt).hexdigest(), "Prompt differs")
        transcript = read(folder / "native_runtime/messages.json")
        transcript = [{key: value for key, value in msg.items() if key != "reasoning_content"}
                      for msg in transcript]
        native = read(folder / "native-generation.json")
        records = result["request_records"]
        require(result["model_calls"] == len(records) == native["requests"] <= case["max_model_calls"],
                "Request accounting differs")
        require(len(list(folder.glob("request-*"))) == len(records), "Unaccounted request folder")
        specifications = [{"type": "function", "function": {
            "name": spec["name"], "description": spec["description"], "parameters": spec["input_schema"]}}
            for spec in read(folder / "tools.json")]
        for number, record in enumerate(records, 1):
            request_folder = folder / f"request-{number:03d}"
            require(read(request_folder / "record.json") == record and record["index"] == number,
                    "Request receipt differs")
            require(sha(request_folder / "request.body") == record["request_sha256"] and
                    sha(request_folder / "response.body") == record["response_sha256"], "Wire bytes differ")
            request, response = read(request_folder / "request.body"), read(request_folder / "response.body")
            require(request["model"] == response["model"] == case["model"] == "gpt-6-astra",
                    "Model routing identity differs")
            require(record["http_status"] == 200 and record["status"] == "valid_reply", "Nonvalid response")
            require(request["reasoning_effort"] == case["effort"] and request["max_tokens"] == 8192 and
                    request["tool_choice"] == "required" and request["tools"] == specifications,
                    "Request options differ")
            require(request["messages"] == transcript[:len(request["messages"])], "Online feedback/history differs")
            require(_usage(response) == record["usage"], "Usage differs from raw response")
            if number == 1:
                require(request["messages"] == [{"role": "user", "content": expected_prompt.decode()}],
                        "Initial model knowledge differs")
                first_requests[(case["pair"], case["effort"])] = request
        usage = usage_totals(records)
        require(usage == result["reported_usage"], "Episode totals differ")
        require(result["protocol_complete"] == (result["finish"] is not None), "Finish endpoint differs")
        turns = read(folder / "tool-turns.json")
        finishes = [row for row in turns if row["tool"] == "finish" and row["result"].get("ok")]
        require(bool(finishes) == result["protocol_complete"], "No executed finish matches receipt")
        rpc = [json.loads(line) for line in (folder / "worker-rpc.jsonl").read_text().splitlines()]
        calls = [row["request"] for row in rpc if "request" in row]
        replies = [row["response"] for row in rpc if "response" in row]
        require(len(calls) == len(replies), "Unanswered worker call")
        require(all(a["id"] == b["id"] for a, b in zip(calls, replies)), "RPC identity differs")
        require(calls[-1]["command"] == "close", "Execution worker was not closed")
        executed = [turn for turn in turns if turn["tool"] == "python" and "output" in turn["result"]]
        execution_rpc = [(a, b) for a, b in zip(calls, replies) if a["command"] == "execute"]
        require(len(executed) == len(execution_rpc), "Executed code count differs")
        for turn, (request, reply) in zip(executed, execution_rpc):
            require(turn["arguments"]["code"] == request["code"] and
                    turn["result"]["output"] == reply["output"] and
                    turn["result"]["task_declared_complete"] == reply["task_declared_complete"],
                    "Tool feedback differs from actual worker response")
        if result["task_success"] is not None:
            score = read(folder / "external-score.json")
            require(score["success"] == result["task_success"] and score["num_tests"] > 0, "External score differs")
            require(score["success"] == (score["fail_count"] == 0 and score["pass_count"] == score["num_tests"]),
                    "Score counts inconsistent")
        else:
            require(result["deadline_hit"], "Unexplained unknown task score")
        row = {"index": index, "task_id": case["task_id"], "effort": case["effort"],
               "pair": case["pair"], "success": result["task_success"],
               "protocol_complete": result["protocol_complete"],
               "appworld_declared_complete": result["appworld_declared_complete"],
               "calls": len(records), **usage, "protocol_s": result["protocol_s"],
               "process_s": result["process_s"], "outer_process_s": receipt["outer_process_s"],
               "model_wait_s": sum(record["host_wait_s"] for record in records),
               "worker_execute_calls": len(executed),
               "result_sha256": sha(folder / "result.json")}
        rows.append(row)
        identities[(case["pair"], case["effort"])] = initial["initial_input_sha256"]
    pairs = sorted({case["pair"] for case in protocol["cases"]})
    for pair in pairs:
        high = dict(first_requests[(pair, "high")])
        low = dict(first_requests[(pair, "low")])
        require(high.pop("reasoning_effort") == "high" and low.pop("reasoning_effort") == "low" and high == low,
                "First paired request differs beyond effort")
        require(identities[(pair, "high")] == identities[(pair, "low")], "Paired initial worlds differ")
    require(sum(row["calls"] for row in rows) == progress["model_requests"] <= protocol["max_model_requests"], "Study accounting differs")
    totals = {}
    for effort in ("high", "low"):
        chosen = [row for row in rows if row["effort"] == effort]
        totals[effort] = {"episodes": len(chosen), "successes": sum(row["success"] is True for row in chosen),
                          "unknown_success": sum(row["success"] is None for row in chosen),
                          "protocol_completions": sum(row["protocol_complete"] for row in chosen)}
        for key in ("calls", "input_tokens", "cached_input_tokens", "uncached_input_tokens", "output_tokens",
                    "reasoning_output_tokens", "total_tokens", "protocol_s", "process_s", "outer_process_s", "model_wait_s"):
            totals[effort][key] = total(chosen, key)
    return {"schema": "appworld-fixed-budget-study-audit-v1", "complete": True, "passed": True,
            "protocol_sha256": sha(protocol_path), "auditor_sha256": sha(Path(__file__)),
            "episodes": len(rows), "model_requests": sum(row["calls"] for row in rows),
            "sealed_files": seals, "paired_initial_request_checks": len(pairs),
            "new_model_calls": 0, "new_world_executions": 0, "new_evaluations": 0,
            "rows": rows, "totals": totals,
            "scope": "frozen development scenarios; not noninferiority or generalization proof"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = audit(args.protocol, args.run)
    write(args.output, result)
    print(json.dumps({key: result[key] for key in ("passed", "episodes", "model_requests", "sealed_files", "totals")}))


if __name__ == "__main__":
    main()
