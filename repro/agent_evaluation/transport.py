"""One episode-wide meter for top-level and helper-generation requests."""
from __future__ import annotations
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import time

from repro.repair.generation import _body_has_secret, _usage, httpx_transport
from . import EFFORTS


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def write_new(path, value):
    with Path(path).open("xb") as stream:
        stream.write(encode(value))


class RequestBudgetExhausted(RuntimeError):
    pass


class MeteredTransport:
    """Native-runtime-compatible callable; no retry or input transformation.

    A failed request still consumes the shared attempt budget. Unknown usage is
    never zero-filled. This meter cannot observe the proxy's upstream retries.
    """
    def __init__(self, *, out: Path, base_url: str, api_key: str, effort: str,
                 max_requests: int = 100, budget_s: float = 900, provider=None,
                 clock=time.perf_counter):
        if effort not in EFFORTS or type(max_requests) is not int or max_requests < 1 or budget_s <= 0:
            raise ValueError("invalid evaluation request configuration")
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=False)
        self.base_url, self.api_key, self.effort = base_url.rstrip("/"), api_key, effort
        self.max_requests, self.budget_s = max_requests, budget_s
        self.provider = provider or httpx_transport(base_url, api_key)
        self.clock, self.started = clock, clock()
        self.records, self.failed, self.role = [], False, "online"

    @contextmanager
    def phase(self, name):
        previous, self.role = self.role, name
        try:
            yield
        finally:
            self.role = previous

    def remaining(self):
        return max(0.0, self.budget_s - (self.clock() - self.started))

    def stopped(self):
        return self.failed or len(self.records) >= self.max_requests or self.remaining() <= 0

    def __call__(self, url, body, timeout_s):
        if self.stopped():
            raise RequestBudgetExhausted("episode request/time budget exhausted or provider failed")
        if url.rstrip("/") != self.base_url + "/chat/completions":
            raise ValueError("unexpected provider endpoint")
        if (body.get("model") != "gpt-6-astra" or body.get("reasoning_effort") != self.effort
                or body.get("max_tokens") != 8192 or body.get("stream", False)
                or body.get("n", 1) != 1):
            raise ValueError("model, effort or output configuration drift")
        raw = encode(body)
        if _body_has_secret(raw, self.api_key):
            raise ValueError("credential present in request body")
        index = len(self.records) + 1
        folder = self.out / f"request_{index:03d}"
        folder.mkdir()
        (folder / "request.body").write_bytes(raw)
        record = {"index": index, "role": self.role, "effort": self.effort,
                  "request_sha256": hashlib.sha256(raw).hexdigest(), "usage": None,
                  "status": "attempted", "http_status": None}
        self.records.append(record)
        write_new(folder / "claim.json", record)
        start = self.clock()
        try:
            status, _, response = self.provider(raw, min(timeout_s, self.remaining()))
            record["http_status"] = status
            if _body_has_secret(response, self.api_key):
                raise ValueError("credential present in response body")
            (folder / "response.body").write_bytes(response)
            record["response_sha256"] = hashlib.sha256(response).hexdigest()
            payload = json.loads(response)
            if isinstance(payload, dict):
                record["usage"] = _usage(payload) if isinstance(payload.get("usage"), dict) else None
                record["response_model"] = payload.get("model")
            valid = (status == 200 and isinstance(payload, dict) and payload.get("choices")
                     and payload.get("model") == "gpt-6-astra")
            record["status"] = "completed" if valid else "provider_error"
            self.failed = not valid
            # A wrong model returned with HTTP 200 is not a usable successful response.
            return (status, payload) if valid else (502, {"error": "provider response failed evaluation checks"})
        except Exception as exc:
            record.update(status="client_or_parse_error", error_type=type(exc).__name__)
            self.failed = True
            return 502, {"error": type(exc).__name__}
        finally:
            record["wall_s"] = self.clock() - start
            write_new(folder / "record.json", record)

    def accounting(self):
        fields = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")
        totals = {}
        for key in fields:
            values = [(r["usage"] or {}).get(key) for r in self.records]
            totals[key] = {"known_sum": sum(v for v in values if v is not None),
                           "unknown_records": sum(v is None for v in values)}
        return {"client_attempts": len(self.records), "provider_failed": self.failed,
                "roles": {name: sum(r["role"] == name for r in self.records)
                          for name in sorted({r["role"] for r in self.records})},
                "usage": totals, "upstream_attempts": None,
                "request_wall_s": sum(r["wall_s"] for r in self.records),
                "max_output_tokens_is_requested_not_verified_hard_cap": True}
