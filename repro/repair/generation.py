"""One auditable candidate-generation attempt; no optimizer or retry scheduler.

The caller freezes prompts, ancestry and branch budgets. This component sends
the exact supplied UTF-8 JSON bytes once, records provider costs independently
of candidate validity, and never repairs model output. CLI defaults to validation
only. Tests inject a transport and never contact a provider.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

from .candidate import SCHEMA, validate_candidate
from .identity import digest
from repro.offline.bundle import write_new
from repro.paired.suite import TASKS

MODEL = "gpt-6-astra"
MAX_REQUEST_BYTES = 128000
MAX_RESPONSE_BYTES = 16 * 1024 * 1024
DEFAULT_BASE_URL = "http://127.0.0.1:18317/v1"
SUBMIT_CANDIDATE_TOOL = {"type": "function", "function": {
    "name": "submit_candidate", "description": "Submit one diagnosis and complete replacement policy; the host supplies immutable provenance.",
    "parameters": {"type": "object", "additionalProperties": False,
        "properties": {
            "diagnosis": {"type": "string"},
            "cells": {"type": "array", "minItems": 1, "maxItems": 16,
                "items": {"type": "object", "additionalProperties": False,
                    "properties": {"title": {"type": "string"}, "code": {"type": "string"}},
                    "required": ["title", "code"]}},
            "finish": {"type": "object", "additionalProperties": False,
                "properties": {"status": {"type": "string", "enum": ["success", "failure", "stuck"]},
                               "summary": {"type": "string"}}, "required": ["status", "summary"]}},
        "required": ["diagnosis", "cells", "finish"]}}}
TOOL_CHOICE = {"type": "function", "function": {"name": "submit_candidate"}}
_SAFE_HEADERS = frozenset({"content-type", "content-encoding", "date", "retry-after",
                          "x-request-id", "request-id", "openai-request-id", "x-openai-request-id"})
_REQUEST_ID_HEADERS = _SAFE_HEADERS - {"content-type", "content-encoding", "date", "retry-after"}


class ResponseTooLarge(RuntimeError):
    """A consumed response prefix exceeded the fixed byte cap; never parse it."""
    def __init__(self, received_bytes, prefix_sha256, status=None):
        super().__init__("provider response exceeded the fixed byte limit")
        self.received_bytes = received_bytes
        self.prefix_sha256 = prefix_sha256
        self.response_status = status


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _strict_json(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            _need(key not in value, "duplicate JSON field")
            value[key] = item
        return value
    def constant(_value):
        raise ValueError("non-finite JSON value")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def validate_request(raw: bytes):
    """Validate the final body size in BYTES, without constructing or editing it."""
    _need(type(raw) is bytes and 0 < len(raw) <= MAX_REQUEST_BYTES, "request must be 1-128000 UTF-8 bytes")
    try:
        body = _strict_json(raw.decode("utf-8"))
    except (UnicodeError, ValueError, TypeError) as exc:
        raise ValueError("request must be strict UTF-8 JSON") from exc
    _need(type(body) is dict, "request must be a JSON object")
    _need(body.get("model") == MODEL and body.get("reasoning_effort") == "high", "request model/reasoning differs")
    _need(type(body.get("max_tokens")) is int and body["max_tokens"] == 8192, "request max_tokens must be 8192")
    _need(body.get("tools") == [SUBMIT_CANDIDATE_TOOL] and body.get("tool_choice") == TOOL_CHOICE,
          "request must freeze the exact single submit_candidate function contract")
    _need(body.get("stream", False) is False and "stream_options" not in body, "streaming requests are unsupported")
    _need(type(body.get("n", 1)) is int and body.get("n", 1) == 1, "only one completion is permitted")
    _need("max_completion_tokens" not in body and "functions" not in body and "function_call" not in body,
          "conflicting generation controls")
    messages = body.get("messages")
    _need(type(messages) is list and messages, "request requires frozen messages")
    _need(all(type(message) is dict and message.get("role") in {"system", "developer", "user", "assistant", "tool"}
              for message in messages), "invalid frozen message")
    return body


def validate_context(context):
    _need(type(context) is dict and set(context) == {"task", "source_bundle_sha256", "parent_policy_sha256"},
          "invalid generation context fields")
    _need(type(context["task"]) is str and context["task"] in TASKS, "unknown context task")
    for name in ("source_bundle_sha256", "parent_policy_sha256"):
        _need(type(context[name]) is str and re.fullmatch(r"[0-9a-f]{64}", context[name]), "invalid context hash")
    return dict(context)


def _endpoint(base_url):
    _need(type(base_url) is str, "invalid base URL")
    parts = urlsplit(base_url)
    _need(parts.scheme in {"http", "https"} and parts.hostname and not parts.username and not parts.password
          and not parts.query and not parts.fragment, "base URL must not contain credentials, query or fragment")
    return base_url.rstrip("/") + "/chat/completions"


def _secret_in(raw, secret):
    if not secret:
        return False
    forms = {secret.encode("utf-8"), json.dumps(secret, ensure_ascii=True)[1:-1].encode("utf-8"),
             json.dumps(secret, ensure_ascii=False)[1:-1].encode("utf-8")}
    return any(value and value in raw for value in forms)


def _body_has_secret(raw, secret):
    """Also inspect JSON-decoded strings, including nested tool-argument JSON."""
    if _secret_in(raw, secret):
        return True
    if not secret:
        return False
    def decode(value):
        # Preserve duplicate object fields for privacy inspection even though
        # the later contract parser correctly rejects them as ambiguous.
        return json.loads(value, object_pairs_hook=lambda pairs: pairs)
    def scan(value, depth=0):
        if isinstance(value, str):
            if secret in value:
                return True
            if depth < 8:
                try:
                    decoded = decode(value)
                except (ValueError, TypeError, RecursionError):
                    return False
                return scan(decoded, depth + 1)
        elif isinstance(value, dict):
            return any(scan(key, depth) or scan(item, depth) for key, item in value.items())
        elif isinstance(value, (list, tuple)):
            return any(scan(item, depth) for item in value)
        return False
    try:
        return scan(decode(raw.decode("utf-8")))
    except (ValueError, TypeError, UnicodeError, RecursionError):
        return False


def httpx_transport(base_url, api_key):
    """One POST, no redirect, no automatic retry, no body reserialization.

    iter_raw preserves response entity bytes, including any content encoding.
    Timeout is an HTTP operation limit; a future suite supplies a hard process
    deadline. Credentials exist only in this closure's Authorization header.
    """
    endpoint = _endpoint(base_url)
    _need(type(api_key) is str and bool(api_key), "network transport requires an API credential")
    def send(raw, timeout_s):
        import httpx
        with httpx.Client(transport=httpx.HTTPTransport(retries=0), trust_env=False,
                          follow_redirects=False, timeout=timeout_s) as client:
            with client.stream("POST", endpoint, content=raw, headers={"Authorization": "Bearer " + api_key,
                    "Content-Type": "application/json", "Accept-Encoding": "identity"}) as response:
                chunks, received, prefix = [], 0, hashlib.sha256()
                for chunk in response.iter_raw(chunk_size=65536):
                    received += len(chunk)
                    prefix.update(chunk)
                    if received > MAX_RESPONSE_BYTES:
                        raise ResponseTooLarge(received, prefix.hexdigest(), response.status_code)
                    chunks.append(chunk)
                return response.status_code, list(response.headers.multi_items()), b"".join(chunks)
    return send


def _usage(payload):
    """Missing optional details stay unknown (null), never invented zeroes."""
    usage = payload.get("usage")
    _need(type(usage) is dict, "missing provider usage")
    values = {}
    for target, source in (("input_tokens", "prompt_tokens"), ("output_tokens", "completion_tokens"),
                           ("total_tokens", "total_tokens")):
        value = usage.get(source)
        _need(type(value) is int and value >= 0, "invalid required provider usage")
        values[target] = value
    _need(values["total_tokens"] == values["input_tokens"] + values["output_tokens"], "inconsistent total tokens")
    for target, section, key, maximum in (("cached_input_tokens", "prompt_tokens_details", "cached_tokens", "input_tokens"),
            ("reasoning_output_tokens", "completion_tokens_details", "reasoning_tokens", "output_tokens")):
        detail = usage.get(section)
        _need(detail is None or type(detail) is dict, "invalid provider detail object")
        value = detail.get(key) if detail is not None else None
        _need(value is None or type(value) is int and 0 <= value <= values[maximum], "invalid provider usage detail")
        values[target] = value
    return values


def _parse_candidate(payload, context):
    choices = payload.get("choices")
    _need(type(choices) is list and len(choices) == 1 and type(choices[0]) is dict, "expected one choice")
    message = choices[0].get("message")
    _need(type(message) is dict and message.get("role") == "assistant", "missing assistant reply")
    calls = message.get("tool_calls")
    _need(type(calls) is list and len(calls) == 1 and type(calls[0]) is dict, "expected one tool call")
    call = calls[0]
    _need(call.get("type") == "function" and type(call.get("function")) is dict, "not a function call")
    function = call["function"]
    _need(function.get("name") == "submit_candidate" and type(function.get("arguments")) is str,
          "unexpected submission function")
    submission = _strict_json(function["arguments"])
    _need(type(submission) is dict and set(submission) == {"diagnosis", "cells", "finish"}, "invalid submission fields")
    _need(type(submission["diagnosis"]) is str and submission["diagnosis"].strip(), "diagnosis must be nonempty text")
    candidate = validate_candidate({"schema": SCHEMA, **context, "cells": submission["cells"], "finish": submission["finish"]})
    return submission["diagnosis"], candidate


def generate(request: bytes, context: dict, out: Path, *, transport=None, api_key=None,
             base_url=DEFAULT_BASE_URL, timeout_s=900, expected_request_sha256=None):
    """Consume one slot; every post-claim outcome is immutable and never retried.

    Injected transport signature: (exact_request_bytes, timeout_s) ->
    (status_int, sequence_of_header_pairs, exact_response_bytes).
    This validates ancestry *identifiers*, not bundle authenticity or gate
    acceptance; the future scheduler and episode executor own those checks.
    """
    validate_request(request)
    context = validate_context(context)
    _need(type(timeout_s) in (int, float) and math.isfinite(timeout_s) and timeout_s > 0, "timeout must be finite and positive")
    request_hash = _sha(request)
    _need(expected_request_sha256 is None or expected_request_sha256 == request_hash, "frozen request hash differs")
    endpoint = _endpoint(base_url)
    key = os.environ.get("OPENAI_API_KEY") if api_key is None else api_key
    _need(key is None or type(key) is str, "credential must be text")
    if transport is None:
        _need(bool(key), "network transport requires an API credential")
    # Never store a credential-bearing endpoint or host context.
    _need(not _secret_in(endpoint.encode(), key) and not _secret_in(json.dumps(context).encode(), key),
          "credential in non-request metadata")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    _need(not any(out.iterdir()), "generation attempt directory is not empty")
    record = {"schema": "pyrua-surrol-repair-generation-v1", "status": "claimed",
        "generator_source_sha256": _sha(Path(__file__).read_bytes()),
        "context": context, "context_sha256": digest(context), "request_sha256": request_hash,
        "request_bytes": len(request), "max_request_bytes": MAX_REQUEST_BYTES,
        "max_response_bytes": MAX_RESPONSE_BYTES, "response_body_complete": False,
        "partial_response_bytes": None, "partial_response_sha256": None,
        "request_limit_unit": "UTF-8 bytes, not tokens", "endpoint": endpoint,
        "requested_model": MODEL, "reasoning_effort": "high", "max_tokens": 8192,
        "timeout_s": timeout_s, "automatic_retries": 0, "http_attempts": 0,
        "transport_kind": "injected" if transport is not None else "httpx_network",
        "http_status": None, "response_sha256": None, "response_bytes": None,
        "response_body_archived": False, "request_body_archived": False,
        "response_model": None, "provider_usage": None, "tokens": None,
        "provider_request_ids": [], "response_id": None,
        "provider_reply_received": False, "usable_candidate": False, "candidate_sha256": None,
        "error_type": None, "error_stage": None,
        "notes": ["One generation attempt, not RSI, a search scheduler or a paper reproduction.",
                  "Provider model is a reported routing identity, not proof of the internal engine.",
                  "Invalid output still consumes this attempt and retains all reported costs.",
                  "Unknown usage is null, not zero; HTTP failure or timeout may still have incurred provider cost.",
                  "Candidate code is not reformatted, repaired or executed by this component."]}
    write_new(out / "claim.json", {"request_sha256": request_hash, "context_sha256": digest(context)})
    started = time.perf_counter()
    stage = "request_archive"
    try:
        if _body_has_secret(request, key):
            write_new(out / "request.redacted.json", {"redacted": True, "reason": "credential_in_body",
                                                       "sha256": request_hash, "bytes": len(request)})
            record.update(status="request_rejected", error_stage="credential_in_request")
            return record
        with (out / "request.body.json").open("xb") as handle:
            handle.write(request)
        record["request_body_archived"] = True
        send = transport if transport is not None else httpx_transport(base_url, key)
        stage = "transport"
        record["http_attempts"] = 1
        status, headers, raw = send(request, timeout_s)
        _need(type(status) is int and 100 <= status <= 599 and type(raw) is bytes, "invalid transport return")
        _need(type(headers) in (list, tuple) and all(type(pair) in (list, tuple) and len(pair) == 2
              and all(type(item) is str for item in pair) for pair in headers), "invalid transport headers")
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ResponseTooLarge(len(raw), _sha(raw), status)
        record.update(http_status=status, response_sha256=_sha(raw), response_bytes=len(raw),
                      response_body_complete=True, provider_reply_received=status == 200)
        stage = "response_archive"
        safe_headers = []
        for name, value in headers:
            if name.lower() in _SAFE_HEADERS:
                if _secret_in(value.encode("utf-8"), key):
                    safe_headers.append({"name": name.lower(), "redacted": True, "sha256": _sha(value.encode("utf-8"))})
                else:
                    safe_headers.append({"name": name.lower(), "value": value})
                    if name.lower() in _REQUEST_ID_HEADERS:
                        record["provider_request_ids"].append({"name": name.lower(), "value": value})
        write_new(out / "response.metadata.json", {"status": status, "body_sha256": _sha(raw),
            "body_bytes": len(raw), "headers_sha256": digest(headers), "safe_headers": safe_headers,
            "header_retention": "allowlisted metadata only; no authorization/cookie headers"})
        if any(name.lower() == "content-encoding" and value.strip().lower() not in {"", "identity"}
               for name, value in headers):
            # Identity was requested; opaque compressed content cannot be
            # credential-scanned safely before archival. Never archive it as
            # though it were inspected JSON, and never silently decompress it.
            write_new(out / "response.redacted.json", {"redacted": True, "reason": "unsupported_content_encoding",
                                                       "sha256": _sha(raw), "bytes": len(raw)})
            record.update(status="integrity_error", error_stage="response_content_encoding")
            return record
        leaked = _body_has_secret(raw, key)
        if leaked:
            write_new(out / "response.redacted.json", {"redacted": True, "reason": "credential_in_body",
                                                       "sha256": _sha(raw), "bytes": len(raw)})
        else:
            with (out / "response.body").open("xb") as handle:
                handle.write(raw)
            record["response_body_archived"] = True
        stage = "provider_integrity"
        try:
            payload = _strict_json(raw.decode("utf-8"))
            _need(type(payload) is dict, "provider body must be an object")
        except (ValueError, TypeError, UnicodeError) as exc:
            record.update(status="integrity_error" if status == 200 else "http_error",
                          error_stage="provider_json", error_type=type(exc).__name__)
            return record
        returned_model = payload.get("model")
        if type(returned_model) is str and not _secret_in(returned_model.encode(), key):
            record["response_model"] = returned_model
        response_id = payload.get("id")
        if type(response_id) is str and not _secret_in(response_id.encode(), key):
            record["response_id"] = response_id
        if not leaked and type(payload.get("usage")) is dict:
            # Retain even an inconsistent provider report as evidence. Only
            # successfully validated counters populate normalized tokens.
            record["provider_usage"] = payload["usage"]
        try:
            record["tokens"] = _usage(payload)
        except (ValueError, TypeError) as exc:
            record.update(error_type=type(exc).__name__, error_stage="provider_usage")
        if leaked:
            record.update(status="integrity_error", error_stage="credential_in_response")
            return record
        if status != 200:
            record["status"] = "http_error"
            return record
        if returned_model != MODEL or record["tokens"] is None:
            record.update(status="integrity_error", error_stage="provider_model" if returned_model != MODEL else "provider_usage")
            return record
        stage = "candidate_parse_or_validation"
        try:
            diagnosis, candidate = _parse_candidate(payload, context)
        except (ValueError, TypeError, SyntaxError, KeyError, RecursionError) as exc:
            record.update(status="invalid_candidate", error_stage=stage, error_type=type(exc).__name__)
            return record
        write_new(out / "diagnosis.json", {"diagnosis": diagnosis})
        write_new(out / "candidate.json", candidate)
        record.update(status="valid_candidate", usable_candidate=True, candidate_sha256=candidate["candidate_sha256"])
        return record
    except BaseException as exc:
        record.update(status="transport_error" if stage == "transport" else "generation_error",
                      error_stage=stage, error_type=type(exc).__name__)
        if isinstance(exc, ResponseTooLarge):
            record.update(partial_response_bytes=exc.received_bytes, partial_response_sha256=exc.prefix_sha256,
                          http_status=exc.response_status, response_body_complete=False)
        if isinstance(exc, KeyboardInterrupt):
            record["status"] = "interrupted"
        return record
    finally:
        record["wall_s"] = time.perf_counter() - started
        write_new(out / "result.json", record)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--timeout-s", type=float, default=900)
    args = parser.parse_args(argv)
    try:
        raw = args.request.read_bytes()
        context = validate_context(_strict_json(args.context.read_text(encoding="utf-8")))
        validate_request(raw)
        key = os.environ.get(args.api_key_env)
        _need(not _body_has_secret(raw, key), "credential in frozen request")
        if not args.run:
            print(json.dumps({"validated_only": True, "request_sha256": _sha(raw), "request_bytes": len(raw),
                              "context_sha256": digest(context), "max_request_bytes": MAX_REQUEST_BYTES}))
            return 0
        if args.out is None:
            parser.error("--run requires --out")
        _need(type(key) is str and bool(key), "selected credential environment variable is missing")
        result = generate(raw, context, args.out, api_key=key, base_url=args.base_url, timeout_s=args.timeout_s)
        print(json.dumps({name: result[name] for name in ("status", "request_sha256", "candidate_sha256")}))
        return 0 if result["status"] == "valid_candidate" else 2
    except Exception as exc:
        print(json.dumps({"status": "validation_error", "error_type": type(exc).__name__}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
