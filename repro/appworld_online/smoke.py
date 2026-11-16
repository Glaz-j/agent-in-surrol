"""Run the unchanged PyRUA loop against scripted replies and actual AppWorld.

No API credential is loaded and no network provider is constructed. Exact
requests, execution feedback and scores remain under the isolated world root.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import time

from .episode import run_episode, write


class ScriptedProvider:
    def __init__(self):
        self.bodies = []

    def __call__(self, raw, timeout):
        body = json.loads(raw)
        self.bodies.append(body)
        index = len(self.bodies)
        messages = body["messages"]
        if index == 2:
            assert json.loads(messages[-1]["content"])["output"].strip() == "1"
        if index == 3:
            assert "not valid JSON" in messages[-1]["content"]
        if index == 4:
            assert "EXPECTED_CELL_ERROR" in messages[-1]["content"]
        if index == 5:
            assert json.loads(messages[-2]["content"])["output"].strip() == "2"
            assert json.loads(messages[-1]["content"])["task_declared_complete"] is True
            assert "EXPECTED_AFTER_COMPLETE" in messages[-1]["content"]
        programs = {
            1: [("python", {"code": "counter = 1\nprint(counter)"})],
            2: [("python", "{")],
            3: [("python", {"code": "counter += 1\nraise RuntimeError('EXPECTED_CELL_ERROR')"})],
            4: [("python", {"code": "print(counter)"}),
                ("python", {"code": "apis.supervisor.complete_task()\nraise RuntimeError('EXPECTED_AFTER_COMPLETE')"})],
            5: [("python", {"code": "counter += 100"}),
                ("finish", {"status": "success", "summary": "Scripted interface check; not a solved task."})],
        }
        calls = [{"id": f"script_{index}_{i}", "type": "function", "function": {
            "name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}
            for i, (name, args) in enumerate(programs[index])]
        response = {"model": "SCRIPTED_NO_MODEL", "choices": [{"finish_reason": "tool_calls", "message": {
            "role": "assistant", "content": None, "tool_calls": calls}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}
        return 200, [], json.dumps(response).encode()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--worker-python", required=True, type=Path)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    out = args.root.resolve() / args.name
    out.mkdir(exist_ok=False)
    if Path(args.name).name != args.name:
        raise ValueError("smoke name must be a simple name")
    started = time.perf_counter()
    epoch_before = time.time()
    results, providers = [], []
    for effort in ("high", "low"):
        provider = ScriptedProvider()
        config = {"mode": "scripted", "model": "SCRIPTED_NO_MODEL", "effort": effort,
                  "task_id": "82e2fac_1", "split": "train", "experiment_name": args.name + "-" + effort,
                  "max_model_calls": 5, "budget_s": 60, "cell_timeout_s": 5}
        result = run_episode(config, out / effort, worker_python=args.worker_python,
                             world_root=args.root, base_url="http://scripted.invalid/v1", provider=provider)
        results.append(result)
        providers.append(provider)
        assert not result["provider_failed"] and not result["infrastructure_failed"], result
        assert result["protocol_complete"] and result["appworld_declared_complete"]
        assert result["task_success"] is False
        assert result["scripted_responses"] == 5 and result["model_calls"] == 0
        turns = json.loads((out / effort / "tool-turns.json").read_bytes())
        assert "Execution has ended" in turns[-2]["result"]["error"]
    assert results[0]["prompt_sha256"] == results[1]["prompt_sha256"]
    assert results[0]["initial_input_sha256"] == results[1]["initial_input_sha256"]
    for high, low in zip(providers[0].bodies, providers[1].bodies):
        high, low = copy.deepcopy(high), copy.deepcopy(low)
        assert high.pop("reasoning_effort") == "high"
        assert low.pop("reasoning_effort") == "low"
        assert high == low, "Paired request differs beyond effort"
    def stall_provider(raw, timeout):
        reply = {"model": "SCRIPTED_NO_MODEL", "choices": [{"finish_reason": "tool_calls", "message": {
            "role": "assistant", "content": None, "tool_calls": [{"id": "stall", "type": "function",
            "function": {"name": "python", "arguments": json.dumps({"code": "while True:\n    pass"})}}]}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}
        return 200, [], json.dumps(reply).encode()
    timeout_config = {"mode": "scripted", "model": "SCRIPTED_NO_MODEL", "effort": "low",
                      "task_id": "82e2fac_1", "split": "train", "experiment_name": args.name + "-timeout",
                      "max_model_calls": 1, "budget_s": 0.15, "cell_timeout_s": 5}
    timeout_result = run_episode(timeout_config, out / "timeout", worker_python=args.worker_python,
                                 world_root=args.root, base_url="http://scripted.invalid/v1", provider=stall_provider)
    assert timeout_result["status"] == "timeout" and timeout_result["deadline_hit"]
    assert not timeout_result["infrastructure_failed"] and not timeout_result["provider_failed"]
    assert timeout_result["task_success"] is None and not timeout_result["protocol_complete"]
    assert 0 < timeout_result["protocol_s"] < 5
    assert not (out / "timeout/external-score.json").exists()
    elapsed = time.perf_counter() - started
    epoch_elapsed = time.time() - epoch_before
    assert 0 < elapsed < 180 and abs(elapsed - epoch_elapsed) < 1
    summary = {"schema": "pyrua-appworld-scripted-smoke-v1", "passed": True,
               "model_calls": 0, "scripted_responses": 11, "worlds": 3,
               "external_task_success": [r["task_success"] for r in results],
               "protocol_complete": [r["protocol_complete"] for r in results],
               "paired_requests_differ_only_in_effort": True,
               "host_deadline_interrupts_worker": True,
               "timeout_state_not_falsely_scored": True,
               "host_elapsed_s": elapsed, "host_epoch_elapsed_s": epoch_elapsed,
               "original_runtime_sha256": json.loads((out / "high/implementation.json").read_bytes())["native_runtime_sha256"]}
    write(out / "summary.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
