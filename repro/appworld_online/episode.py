"""Fresh PyRUA-loop AppWorld episode, with exact wire records and offline scoring.

There is deliberately no standalone live-run CLI. A study dispatcher must freeze
the task list, order and aggregate budget before calling this with a live key.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

import repro.code_as_action
from pyrualean.openai_runtime import run_openai_agent
from repro.repair.generation import _body_has_secret, _usage, httpx_transport

from .bridge import AppWorldToolkit, ROOT, WorldBridge


def write(path, value):
    Path(path).write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prompt(context, config):
    contract = """# Online code execution
You operate the task's applications through python(code), a persistent Python
session with the documented apis object. Variables, functions and imports persist
between calls. Print observations you need for the next decision. The tool returns
execution output or error text; a trailing expression alone is not an observation.
Use helpers, loops and API response checks to carry out steps that can be decided
in code. You can obtain more observations and revise code after tool feedback.
API effects and variable changes before an exception are not rolled back. Account
for those effects when retrying. Use only public application APIs and their
documented capabilities. Do not inspect host files, evaluation code or internals.
The environment supplies its task date to Python date/time functions.

# Documentation and task completion
The application overview and documentation-discovery APIs are provided below.
Use these APIs from python to look up any application's API contract as needed.
The supervisor APIs describe the task, account access and completion procedure.
When the task is done, declare completion using the documented supervisor API,
including an answer when required by the task. Then call finish(status, summary).
If you cannot make progress, finish with failure or stuck and explain briefly.
finish ends the agent episode; it does not execute an application action.
A declaration of completion is not an external success verdict. The final task
state is evaluated after the episode; that evaluation is never tool feedback.
Once completion is declared, further python calls are refused; finish remains
available. No resetting or rolling back the task world is allowed.
"""
    budget = (f"\n# Shared budget\nAt most {config['max_model_calls']} model requests and "
              f"{config['budget_s']:g} seconds for online interaction, including finish. "
              f"Each Python execution has a {config['cell_timeout_s']} second limit and "
              "a 1000 API request limit. Multiple tools in a reply execute in order; "
              "all tools of the final allowed reply are processed. No action executes "
              "after finish or an episode stop. Tool-result text uses the original "
              "PyRUA 20000-character transport limit.\n")
    return contract + budget + "\n# Public task and API context\n" + json.dumps(context, ensure_ascii=False, indent=2)


class RecordedTransport:
    def __init__(self, out, config, *, base_url, api_key, provider=None):
        self.out, self.config = Path(out), config
        self.base_url, self.key = base_url, api_key
        self.provider = provider
        self.records = []
        self.failed = False
        if config["mode"] == "scripted":
            if provider is None or api_key:
                raise ValueError("Scripted tests require an injected provider and no credential")
        elif config["mode"] == "online":
            if provider is not None or not api_key:
                raise ValueError("Online runs require actual transport and an explicit credential")
        else:
            raise ValueError("Unknown mode")

    def stopped(self):
        return self.failed or len(self.records) >= self.config["max_model_calls"]

    def __call__(self, url, body, timeout_s):
        if self.stopped():
            raise RuntimeError("Request budget exhausted")
        if (body.get("model") != self.config["model"] or
                body.get("reasoning_effort") != self.config["effort"]):
            self.failed = True
            raise RuntimeError("Runtime model or effort differs from episode config")
        raw = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        if _body_has_secret(raw, self.key):
            self.failed = True
            raise RuntimeError("Credential appeared in request body")
        folder = self.out / f"request-{len(self.records) + 1:03d}"
        folder.mkdir()
        (folder / "request.body").write_bytes(raw)
        record = {"index": len(self.records) + 1, "request_sha256": sha(folder / "request.body"),
                  "status": "started", "usage": None, "http_status": None,
                  "mode": self.config["mode"]}
        self.records.append(record)
        write(folder / "record.json", record)
        started = time.perf_counter()
        try:
            provider = self.provider or httpx_transport(self.base_url, self.key)
            status, headers, reply = provider(raw, timeout_s)
            record["http_status"] = status
            if _body_has_secret(reply, self.key):
                raise RuntimeError("Credential appeared in response body")
            (folder / "response.body").write_bytes(reply)
            record["response_sha256"] = sha(folder / "response.body")
            payload = json.loads(reply)
            if not isinstance(payload, dict):
                raise RuntimeError("Provider response is not a JSON object")
            record["response_model"] = payload.get("model")
            if isinstance(payload.get("usage"), dict):
                record["usage"] = _usage(payload)
            if status != 200 or payload.get("model") != self.config["model"] or not payload.get("choices"):
                raise RuntimeError("Provider response contract failed")
            if record["usage"] is None:
                raise RuntimeError("Provider usage unavailable")
            record["status"] = "valid_reply"
            return status, payload
        except Exception as exc:
            self.failed = True
            record.update(status="provider_error", error_type=type(exc).__name__)
            raise
        finally:
            record["host_wait_s"] = time.perf_counter() - started
            write(folder / "record.json", record)


def usage_totals(records):
    result = {}
    for field in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens"):
        values = [(row.get("usage") or {}).get(field) for row in records]
        result[field] = sum(values) if all(value is not None for value in values) else None
    result["uncached_input_tokens"] = (
        result["input_tokens"] - result["cached_input_tokens"]
        if result["input_tokens"] is not None and result["cached_input_tokens"] is not None else None
    )
    return result


def implementation():
    from pyrualean import openai_runtime
    import repro.repair.generation as transport_source
    sources = list(Path(__file__).parent.glob("*.py"))
    sources.extend(sorted((ROOT / "resources/external/PyRUA-Lean-main/src/pyrualean").rglob("*.py")))
    sources.extend([Path(transport_source.__file__), ROOT / "repro/code_as_action/__init__.py"])
    return {"native_runtime_sha256": sha(openai_runtime.__file__),
            "python": sys.version, "controller_executable": sys.executable,
            "source_sha256": {str(path.relative_to(ROOT)): sha(path) for path in sorted(set(sources))}}


def run_episode(config, out, *, worker_python, world_root, base_url, api_key=None, provider=None):
    """Caller owns the frozen study limit and outer process watchdog."""
    if (config["effort"] not in ("high", "low") or config["split"] not in ("train", "dev") or
            type(config["max_model_calls"]) is not int or not 1 <= config["max_model_calls"] <= 40 or
            not 0 < config["budget_s"] <= 900 or not 1 <= config["cell_timeout_s"] <= 30):
        raise ValueError("Invalid bounded episode configuration")
    if config["mode"] == "online" and config["model"] != "gpt-6-astra":
        raise ValueError("Online model must match the research baseline")
    out = Path(out).resolve()
    if out.is_relative_to(ROOT):
        raise ValueError("AppWorld raw evidence must be outside Git")
    out.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    write(out / "config.json", config)
    write(out / "implementation.json", implementation())
    result = {"schema": "pyrua-appworld-online-episode-v1", "config": config,
              "task_success": None, "protocol_complete": False, "appworld_declared_complete": False,
              "status": "boot_error", "provider_failed": False, "infrastructure_failed": False,
              "model_calls": 0, "scripted_responses": 0, "upstream_proxy_retries": None,
              "client_retries": 0, "client_max_tokens": 8192, "upstream_hard_output_cap_verified": False}
    write(out / "attempt.json", result)
    bridge = toolkit = transport = None
    try:
        transport = RecordedTransport(out, config, base_url=base_url, api_key=api_key, provider=provider)
        bridge = WorldBridge(python=worker_python, root=world_root, task_id=config["task_id"],
                             experiment=config["experiment_name"], split=config["split"], out=out,
                             cell_timeout=config["cell_timeout_s"])
        write(out / "initial.json", bridge.initial)
        task_prompt = prompt(bridge.initial["context"], config)
        (out / "prompt.txt").write_bytes(task_prompt.encode())
        result["prompt_sha256"] = sha(out / "prompt.txt")
        result["initial_input_sha256"] = bridge.initial["initial_input_sha256"]
        toolkit = AppWorldToolkit(bridge)
        write(out / "tools.json", toolkit.get_tools_spec())
        result["startup_s"] = time.perf_counter() - started
        execution_start = time.perf_counter()
        result["status"] = "executing"
        generation = run_openai_agent(
            task_prompt, [], toolkit, model=config["model"], base_url=base_url, api_key=None,
            max_turns=None, budget_s=config["budget_s"], out_dir=out / "native_runtime",
            arm="cells", max_tokens=8192, extra_body={"reasoning_effort": config["effort"]},
            tool_choice="required", nudges=0, retries=0, request_timeout_s=config["budget_s"],
            transport=transport, should_stop=lambda: transport.stopped() or toolkit.stopped,
            on_timeout=toolkit.stop,
        )
        result["protocol_s"] = time.perf_counter() - execution_start
        write(out / "native-generation.json", generation)
        write(out / "tool-turns.json", toolkit.turns)
        result.update(protocol_complete=toolkit.finish is not None, finish=toolkit.finish,
                      appworld_declared_complete=toolkit.task_declared_complete,
                      native_status=generation["status"], provider_failed=transport.failed,
                      deadline_hit=toolkit.deadline_hit,
                      infrastructure_failed=(toolkit.infrastructure_failed or bridge.failed) and not toolkit.deadline_hit)
        result["status"] = ("provider_error" if transport.failed else "timeout" if toolkit.deadline_hit
                            else "worker_error" if toolkit.stopped else "protocol_finished" if toolkit.finish
                            else "request_limit" if transport.stopped() else "no_tool_reply")
        bridge.close()
        if not result["infrastructure_failed"] and not toolkit.stopped:
            score_start = time.perf_counter()
            score = bridge.evaluate()
            result.update(task_success=score["success"], scoring_s=time.perf_counter() - score_start)
    except Exception as exc:
        result.update(status="host_error", error_type=type(exc).__name__, infrastructure_failed=True)
        (out / "host-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        if toolkit is not None:
            write(out / "tool-turns.json", toolkit.turns)
        if bridge is not None:
            try:
                bridge.close()
            except Exception as exc:
                result.update(close_error_type=type(exc).__name__, infrastructure_failed=True)
        if transport is not None:
            result["provider_failed"] = transport.failed
            result["model_calls" if config["mode"] == "online" else "scripted_responses"] = len(transport.records)
            result["request_records"] = transport.records
            # Authority for accounting is exact wire usage; native diagnostics
            # replace missing fields with zero and must not be used for billing.
            result["reported_usage" if config["mode"] == "online" else "synthetic_usage"] = usage_totals(transport.records)
        result["process_s"] = time.perf_counter() - started
        result["evidence_sha256"] = {str(path.relative_to(out)): sha(path)
                                    for path in sorted(out.rglob("*")) if path.is_file()}
        write(out / "result.json", result)
    return result
