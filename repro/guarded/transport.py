"""Arbitrate recorded code, bounded local continuation and online replanning."""
from __future__ import annotations

import copy
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

from repro.adaptive.blocks import response
from .monitor import assess, retry_code, STATEFUL
from repro.offline.identity import digest
from repro.repair.generation import _body_has_secret, _usage, httpx_transport

METHODS = ("retry_contract", "fixed", "retry_flags", "retry_progress", "hybrid_flags", "hybrid_progress", "periodic", "online")


class ArbitrationTransport:
    def __init__(self, responses, robo, recorder, *, method, out, max_model_calls=2,
                 max_local_retries=2, api_key=None, base_url="http://127.0.0.1:18317/v1", provider=None):
        if method not in METHODS or max_model_calls < 0 or max_local_retries < 0:
            raise ValueError("invalid arbitration configuration")
        self.responses = copy.deepcopy(responses)
        self.robo, self.recorder, self.method = robo, recorder, method
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=False)
        self.index = self.cursor = self.local_retries = self.model_calls = self.motion_count = 0
        self.last_periodic = 0
        self.max_model_calls, self.max_local_retries = max_model_calls, max_local_retries
        self.online = method == "online"
        self.failed = False
        self.key = api_key
        self.provider = provider
        self.base_url = base_url
        self.records = []
        self.model_records = []
        self.wait_s = 0.0

    def stopped(self):
        return self.failed or (self.online and self.model_calls >= self.max_model_calls) or (
            not self.online and self.index >= len(self.responses))

    def _record(self, row):
        self.records.append(row)
        with (self.out / "decisions.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    def __call__(self, url, body, timeout_s):
        del url
        if self.stopped():
            raise RuntimeError("arbitration exhausted")
        events = self.recorder.primitives[self.cursor:]
        if self.method == "fixed":
            states, decision = [], {"alarm": False, "reason": "fixed", "phase": "unknown"}
        else:
            # Obtain monitoring observations through the public API so the
            # ledger accounts for every extra query. Never call host-only state.
            states = [asdict(self.robo.state(arm)) for arm in range(self.robo.n_arms)]
            decision = assess(events, states, progress=self.method in ("retry_contract", "retry_progress", "hybrid_progress"),
                              next_response=self.responses[self.index] if self.method == "retry_contract" and self.index < len(self.responses) else None)
        self.cursor = len(self.recorder.primitives)
        self.motion_count += sum(e["name"] in STATEFUL for e in events)
        done = bool(states and (states[0]["success"] or states[0]["truncated"]))
        periodic = self.method == "periodic" and self.motion_count >= self.last_periodic + 2
        row = {"decision_index": len(self.records), "cached_index": self.index,
               "observed_primitives": len(events), "assessment": decision,
               "step": states[0]["step"] if states else None, "action": "cached"}
        if done:
            self._record({**row, "action": "finish"})
            self.index = len(self.responses)
            return self._local({"role": "assistant", "content": None, "tool_calls": [{
                "id": "terminal_finish", "type": "function", "function": {"name": "finish",
                "arguments": json.dumps({"status": "success" if states[0]["success"] else "failure", "summary": "Backend terminal state."})}}]})
        alarm = decision["alarm"]
        if alarm and self.method in ("retry_contract", "retry_flags", "retry_progress", "hybrid_progress") and self.local_retries < self.max_local_retries:
            code = retry_code(events, states)
            if code is not None:
                self.local_retries += 1
                self._record({**row, "action": "local_retry", "code": code})
                return self._local(response(code, f"local_retry_{self.local_retries}"))
        trigger = self.online or periodic or (alarm and self.method.startswith("hybrid"))
        if trigger and self.max_model_calls > self.model_calls:
            self.online = True  # New model program owns the remainder; no stale cached tail resumes.
            self.last_periodic = self.motion_count
            self._record({**row, "action": "model"})
            return self._model(body, states, decision, timeout_s)
        if self.index >= len(self.responses):
            raise RuntimeError("no cached continuation")
        message = self.responses[self.index]
        self.index += 1
        self._record(row)
        return self._local(message)

    @staticmethod
    def _local(message):
        return 200, {"model": "LOCAL_RECORDED_OR_RECOVERY_CODE", "choices": [{"message": copy.deepcopy(message), "finish_reason": "tool_calls"}],
                     "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}

    def _model(self, body, states, decision, timeout_s):
        request = copy.deepcopy(body)
        request["messages"].append({"role": "user", "content":
            "Current public robot observations and program progress follow. Take over the remaining episode; the old cached tail will not resume. "
            "Use existing namespace values only if still appropriate; you can query current state. The original horizon and success predicate remain unchanged.\n"
            + json.dumps({"states": states, "assessment": decision})})
        raw = json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode()
        if _body_has_secret(raw, self.key):
            self.failed = True
            raise RuntimeError("credential found in request")
        self.model_calls += 1
        folder = self.out / f"model_{self.model_calls:02d}"
        folder.mkdir()
        (folder / "request.body").write_bytes(raw)
        record = {"attempt": self.model_calls, "request_sha256": hashlib.sha256(raw).hexdigest(),
                  "status": "started", "tokens": None}
        start = time.perf_counter()
        try:
            provider = self.provider or httpx_transport(self.base_url, self.key)
            status, headers, reply = provider(raw, timeout_s)
            record.update(http_status=status, response_sha256=hashlib.sha256(reply).hexdigest())
            if _body_has_secret(reply, self.key):
                raise RuntimeError("credential in response")
            (folder / "response.body").write_bytes(reply)
            payload = json.loads(reply)
            record["response_model"] = payload.get("model")
            record["tokens"] = _usage(payload)
            if status != 200 or payload.get("model") != "gpt-6-astra" or not payload.get("choices"):
                raise RuntimeError("provider response contract")
            record["status"] = "valid_reply"
            return status, payload
        except BaseException as exc:
            self.failed = True  # Suppress even native runtime's special 429 retry loop.
            record.update(status="provider_error", error_type=type(exc).__name__)
            raise
        finally:
            record["wall_s"] = time.perf_counter()-start
            self.wait_s += record["wall_s"]
            self.model_records.append(record)
            (folder / "record.json").write_text(json.dumps(record, indent=2), encoding="utf-8")

    def accounting(self):
        counters = {}
        for key in ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens"):
            values = [r["tokens"][key] for r in self.model_records if r["tokens"] is not None and r["tokens"][key] is not None]
            counters[key] = sum(values) if len(values) == len(self.model_records) else None
        return {"model_calls": self.model_calls, "model_wait_s": self.wait_s, "local_retries": self.local_retries,
                "cached_responses_consumed": self.index, "provider_failed": self.failed,
                "model_records": self.model_records, "cost_usd": None, **counters}
