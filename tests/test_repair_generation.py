"""One-shot generator contract tests; all transports are injected, no network."""
import contextlib
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repro.repair import generation as module


class FakeTransport:
    def __init__(self, raw, status=200, headers=None, error=None):
        self.raw, self.status = raw, status
        self.headers = headers if headers is not None else [("x-request-id", "provider-request-1")]
        self.error, self.calls = error, []

    def __call__(self, raw, timeout):
        self.calls.append((raw, timeout))
        if self.error is not None:
            raise self.error
        return self.status, self.headers, self.raw


class RepairGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.key = "test-secret-never-archive-123"
        self.context = {"task": "NeedleReach", "source_bundle_sha256": "a" * 64, "parent_policy_sha256": "b" * 64}
        self.body = {"model": module.MODEL, "reasoning_effort": "high", "max_tokens": 8192,
            "messages": [{"role": "user", "content": "Synthetic schema test; do not operate a robot."}],
            "tools": [copy.deepcopy(module.SUBMIT_CANDIDATE_TOOL)], "tool_choice": copy.deepcopy(module.TOOL_CHOICE)}
        self.submission = {"diagnosis": "Synthetic diagnosis only.", "cells": [
            {"title": "observe", "code": "# 精确保留\r\nx = robo.state()\r\n\r\nprint(x)\r\n"}],
            "finish": {"status": "stuck", "summary": "Synthetic only"}}
        self.payload = {"id": "resp_fake", "model": module.MODEL,
            "usage": {"prompt_tokens": 101, "completion_tokens": 23, "total_tokens": 124,
                "prompt_tokens_details": {"cached_tokens": 11}, "completion_tokens_details": {"reasoning_tokens": 7}},
            "choices": [{"message": {"role": "assistant", "tool_calls": [{"id": "submit_1", "type": "function",
                "function": {"name": "submit_candidate", "arguments": json.dumps(self.submission, ensure_ascii=False)}}]},
                "finish_reason": "tool_calls"}]}

    def request(self, body=None):
        return json.dumps(self.body if body is None else body, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"

    def response(self, payload=None):
        return json.dumps(self.payload if payload is None else payload, ensure_ascii=False, indent=1).encode("utf-8") + b"\n"

    def run_generation(self, *, payload=None, raw=None, request=None, label="attempt", status=200, headers=None, error=None):
        transport = FakeTransport(self.response(payload) if raw is None else raw, status, headers, error)
        result = module.generate(self.request() if request is None else request, self.context, self.root / label,
                                 transport=transport, api_key=self.key, timeout_s=7)
        return result, transport, self.root / label

    def assert_no_secret_files(self, folder):
        for path in folder.rglob("*"):
            if path.is_file():
                self.assertNotIn(self.key.encode(), path.read_bytes(), path.name)

    def test_one_exact_request_and_response_costs_and_host_injected_provenance(self):
        before = copy.deepcopy(self.context)
        result, transport, out = self.run_generation()
        self.assertEqual(result["status"], "valid_candidate")
        self.assertEqual(transport.calls, [(self.request(), 7)])
        self.assertEqual((out / "request.body.json").read_bytes(), self.request())
        self.assertEqual((out / "response.body").read_bytes(), self.response())
        self.assertEqual(result["request_sha256"], hashlib.sha256(self.request()).hexdigest())
        self.assertEqual(result["response_sha256"], hashlib.sha256(self.response()).hexdigest())
        self.assertEqual(result["http_attempts"], 1)
        self.assertEqual(result["automatic_retries"], 0)
        self.assertEqual(result["provider_usage"], self.payload["usage"])
        self.assertEqual(result["tokens"], {"input_tokens": 101, "cached_input_tokens": 11,
            "output_tokens": 23, "reasoning_output_tokens": 7, "total_tokens": 124})
        self.assertEqual(result["provider_request_ids"], [{"name": "x-request-id", "value": "provider-request-1"}])
        self.assertEqual(result["response_id"], "resp_fake")
        candidate = json.loads((out / "candidate.json").read_text(encoding="utf-8"))
        self.assertEqual(candidate["cells"], self.submission["cells"])
        for key, value in self.context.items():
            self.assertEqual(candidate[key], value)
        self.assertEqual(self.context, before)
        self.assertEqual(json.loads((out / "result.json").read_text(encoding="utf-8")), result)
        self.assert_no_secret_files(out)

    def test_invalid_json_code_schema_and_multiple_submissions_still_keep_usage(self):
        for name in ("arguments", "code", "extra_field", "multiple", "wrong_function", "text_only"):
            with self.subTest(name=name):
                payload = copy.deepcopy(self.payload)
                call = payload["choices"][0]["message"]["tool_calls"][0]
                if name == "arguments": call["function"]["arguments"] = "```json\n{}\n```"
                if name == "code":
                    submission = copy.deepcopy(self.submission)
                    submission["cells"][0]["code"] = "import os"
                    call["function"]["arguments"] = json.dumps(submission)
                if name == "extra_field":
                    submission = dict(self.submission, task="BiPegTransfer")
                    call["function"]["arguments"] = json.dumps(submission)
                if name == "multiple": payload["choices"][0]["message"]["tool_calls"].append(copy.deepcopy(call))
                if name == "wrong_function": call["function"]["name"] = "python"
                if name == "text_only": payload["choices"][0]["message"] = {"role": "assistant", "content": "cannot solve"}
                result, transport, out = self.run_generation(payload=payload, label=name)
                self.assertEqual(result["status"], "invalid_candidate")
                self.assertEqual(result["tokens"]["total_tokens"], 124)
                self.assertEqual(len(transport.calls), 1)
                self.assertFalse(result["usable_candidate"])
                self.assertFalse((out / "candidate.json").exists())
                self.assertEqual((out / "response.body").read_bytes(), self.response(payload))

    def test_bad_model_and_required_usage_are_integrity_errors_without_candidate(self):
        for name in ("wrong_model", "missing_model", "missing_usage", "missing_total", "bool", "negative", "sum", "cached", "reasoning"):
            with self.subTest(name=name):
                payload = copy.deepcopy(self.payload)
                if name == "wrong_model": payload["model"] = "different-route"
                if name == "missing_model": del payload["model"]
                if name == "missing_usage": del payload["usage"]
                if name == "missing_total": del payload["usage"]["total_tokens"]
                if name == "bool": payload["usage"]["completion_tokens"] = True
                if name == "negative": payload["usage"]["prompt_tokens"] = -1
                if name == "sum": payload["usage"]["total_tokens"] = 1
                if name == "cached": payload["usage"]["prompt_tokens_details"]["cached_tokens"] = 102
                if name == "reasoning": payload["usage"]["completion_tokens_details"]["reasoning_tokens"] = 24
                result, transport, out = self.run_generation(payload=payload, label=name)
                self.assertEqual(result["status"], "integrity_error")
                self.assertEqual(len(transport.calls), 1)
                self.assertFalse((out / "candidate.json").exists())
                if name in ("wrong_model", "missing_model"):
                    self.assertEqual(result["tokens"]["total_tokens"], 124)

    def test_missing_optional_usage_details_are_unknown_not_zero(self):
        payload = copy.deepcopy(self.payload)
        del payload["usage"]["prompt_tokens_details"]
        del payload["usage"]["completion_tokens_details"]
        result, _, _ = self.run_generation(payload=payload)
        self.assertEqual(result["status"], "valid_candidate")
        self.assertIsNone(result["tokens"]["cached_input_tokens"])
        self.assertIsNone(result["tokens"]["reasoning_output_tokens"])
        self.assertEqual(result["provider_usage"], payload["usage"])

    def test_malformed_usage_is_preserved_as_untrusted_evidence_not_normalized_cost(self):
        payload = copy.deepcopy(self.payload)
        payload["usage"]["total_tokens"] = -1
        result, _, _ = self.run_generation(payload=payload)
        self.assertEqual(result["status"], "integrity_error")
        self.assertIsNone(result["tokens"])
        self.assertEqual(result["provider_usage"], payload["usage"])

    def test_http_errors_and_transport_exception_are_retained_without_retry(self):
        for status in (401, 403, 404, 429, 500, 503):
            result, transport, out = self.run_generation(status=status, raw=b'{"error":"unavailable"}', label=str(status))
            self.assertEqual(result["status"], "http_error")
            self.assertEqual(result["http_status"], status)
            self.assertEqual(len(transport.calls), 1)
            self.assertIsNone(result["tokens"])
            self.assertTrue((out / "response.body").exists())
        result, transport, out = self.run_generation(error=TimeoutError(self.key), label="timeout")
        self.assertEqual(result["status"], "transport_error")
        self.assertEqual(result["error_type"], "TimeoutError")
        self.assertEqual(len(transport.calls), 1)
        self.assertIsNone(result["http_status"])
        self.assertIsNone(result["tokens"])
        self.assert_no_secret_files(out)

    def test_duplicate_outer_json_is_integrity_error_duplicate_arguments_invalid_candidate(self):
        raw = self.response().replace(b'"model": "gpt-6-astra"', b'"model":"gpt-6-astra","model":"gpt-6-astra"')
        result, _, _ = self.run_generation(raw=raw, label="outer")
        self.assertEqual(result["status"], "integrity_error")
        payload = copy.deepcopy(self.payload)
        payload["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = '{"diagnosis":"a","diagnosis":"b"}'
        result, _, _ = self.run_generation(payload=payload, label="arguments")
        self.assertEqual(result["status"], "invalid_candidate")
        self.assertEqual(result["tokens"]["total_tokens"], 124)

    def test_exact_utf8_byte_limit_counts_multibyte_messages_and_schema(self):
        body = copy.deepcopy(self.body)
        body["messages"][0]["content"] = ""
        overhead = len(self.request(body))
        body["messages"][0]["content"] = "x" * (module.MAX_REQUEST_BYTES - overhead)
        raw = self.request(body)
        self.assertEqual(len(raw), 128000)
        module.validate_request(raw)
        with self.assertRaises(ValueError): module.validate_request(raw + b" ")
        body["messages"][0]["content"] = "中" * 43000
        self.assertLess(len(self.request(body).decode()), 128000)
        with self.assertRaises(ValueError): module.validate_request(self.request(body))

    def test_wrong_frozen_config_or_hash_rejected_before_claim_or_transport(self):
        for field, value in (("model", "other"), ("reasoning_effort", "low"), ("max_tokens", 100),
                             ("stream", True), ("n", 2), ("tool_choice", "auto")):
            body = dict(self.body, **{field: value})
            transport = FakeTransport(self.response())
            with self.subTest(field=field), self.assertRaises(ValueError):
                module.generate(self.request(body), self.context, self.root / field, transport=transport, api_key=self.key)
            self.assertFalse(transport.calls)
            self.assertFalse((self.root / field).exists())
        with self.assertRaises(ValueError):
            module.generate(self.request(), self.context, self.root / "hash", transport=FakeTransport(self.response()),
                            api_key=self.key, expected_request_sha256="f" * 64)
        self.assertFalse((self.root / "hash").exists())

    def test_request_credential_raw_and_unicode_escaped_never_sent_or_archived(self):
        body = copy.deepcopy(self.body)
        body["messages"][0]["content"] = self.key
        raw = self.request(body)
        escaped = "".join(f"\\u{ord(char):04x}" for char in self.key).encode()
        for label, request in (("raw", raw), ("escaped", raw.replace(self.key.encode(), escaped))):
            result, transport, out = self.run_generation(request=request, label=label)
            self.assertEqual(result["status"], "request_rejected")
            self.assertEqual(result["http_attempts"], 0)
            self.assertFalse(transport.calls)
            self.assertFalse((out / "request.body.json").exists())
            self.assertTrue((out / "request.redacted.json").exists())
            self.assert_no_secret_files(out)

    def test_response_credential_in_raw_or_nested_json_is_hash_only_and_never_usable(self):
        submission = dict(self.submission, diagnosis=self.key)
        payload = copy.deepcopy(self.payload)
        payload["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = json.dumps(submission)
        plain = self.response(payload)
        arguments = json.dumps(submission).replace(self.key, "".join(f"\\u{ord(char):04x}" for char in self.key))
        payload["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = arguments
        for label, raw in (("plain", plain), ("nested_escaped", self.response(payload))):
            result, transport, out = self.run_generation(raw=raw, label=label)
            self.assertEqual(result["status"], "integrity_error")
            self.assertEqual(result["error_stage"], "credential_in_response")
            self.assertEqual(result["response_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertFalse((out / "response.body").exists())
            self.assertFalse((out / "diagnosis.json").exists())
            self.assertFalse((out / "candidate.json").exists())
            self.assertEqual(result["tokens"]["total_tokens"], 124)
            self.assertIsNone(result["provider_usage"])
            self.assertEqual(len(transport.calls), 1)
            self.assert_no_secret_files(out)

    def test_nonidentity_encoded_response_is_not_archived_before_secret_scan(self):
        raw = gzip.compress(self.key.encode())
        result, _, out = self.run_generation(raw=raw, headers=[("Content-Encoding", "gzip")])
        self.assertEqual(result["status"], "integrity_error")
        self.assertEqual(result["error_stage"], "response_content_encoding")
        self.assertEqual(result["response_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertFalse((out / "response.body").exists())
        self.assertTrue((out / "response.redacted.json").exists())
        self.assert_no_secret_files(out)

    def test_sensitive_or_credential_bearing_response_headers_are_not_recorded(self):
        result, _, out = self.run_generation(headers=[("Authorization", "Bearer " + self.key),
            ("Set-Cookie", "credential=" + self.key), ("X-Request-Id", self.key), ("Date", "safe")])
        self.assertEqual(result["status"], "valid_candidate")
        self.assertEqual(result["provider_request_ids"], [])
        metadata = json.loads((out / "response.metadata.json").read_text(encoding="utf-8"))
        self.assertEqual([header["name"] for header in metadata["safe_headers"]], ["x-request-id", "date"])
        self.assertTrue(metadata["safe_headers"][0]["redacted"])
        self.assert_no_secret_files(out)

    def test_completed_and_failed_attempts_cannot_be_overwritten(self):
        for label, error in (("success", None), ("failure", RuntimeError("synthetic"))):
            _, _, out = self.run_generation(label=label, error=error)
            snapshot = {path.name: path.read_bytes() for path in out.iterdir()}
            transport = FakeTransport(self.response())
            with self.assertRaises(ValueError):
                module.generate(self.request(), self.context, out, transport=transport, api_key=self.key)
            self.assertFalse(transport.calls)
            self.assertEqual(snapshot, {path.name: path.read_bytes() for path in out.iterdir()})

    def test_cli_default_validates_without_transport_or_output(self):
        request, context = self.root / "request.json", self.root / "context.json"
        request.write_bytes(self.request())
        context.write_text(json.dumps(self.context), encoding="utf-8")
        output = io.StringIO()
        with patch.object(module, "generate") as generate, contextlib.redirect_stdout(output):
            code = module.main(["--request", str(request), "--context", str(context), "--out", str(self.root / "absent")])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output.getvalue())["validated_only"])
        generate.assert_not_called()
        self.assertFalse((self.root / "absent").exists())

    def test_nonfinite_timeout_and_url_credentials_refused_before_output(self):
        for value in (float("nan"), float("inf"), 0, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.generate(self.request(), self.context, self.root / "absent", transport=FakeTransport(self.response()),
                                api_key=self.key, timeout_s=value)
        with self.assertRaises(ValueError):
            module.generate(self.request(), self.context, self.root / "absent", transport=FakeTransport(self.response()),
                            api_key=self.key, base_url="http://name:password@localhost/v1")
        self.assertFalse((self.root / "absent").exists())

    def test_cli_missing_selected_key_does_not_fall_back_to_other_environment_key(self):
        request, context = self.root / "request.json", self.root / "context.json"
        request.write_bytes(self.request())
        context.write_text(json.dumps(self.context), encoding="utf-8")
        with patch.dict("os.environ", {"OPENAI_API_KEY": self.key}, clear=True), \
             patch.object(module, "generate") as generate, contextlib.redirect_stdout(io.StringIO()):
            code = module.main(["--request", str(request), "--context", str(context), "--run",
                                "--api-key-env", "SELECTED_BUT_MISSING", "--out", str(self.root / "absent")])
        self.assertEqual(code, 2)
        generate.assert_not_called()
        self.assertFalse((self.root / "absent").exists())

    def test_network_adapter_uses_raw_bytes_one_post_and_no_retry_or_redirect(self):
        # Mock both constructors before the adapter is called: no socket/server.
        with patch("httpx.HTTPTransport") as http_transport, patch("httpx.Client") as client_type:
            client = client_type.return_value.__enter__.return_value
            response = client.stream.return_value.__enter__.return_value
            response.status_code = 200
            response.headers.multi_items.return_value = [("x-request-id", "mock-only")]
            response.iter_raw.return_value = iter([b'{"a":', b' 1}\r\n'])
            transport = module.httpx_transport(module.DEFAULT_BASE_URL, self.key)
            received = transport(self.request(), 7)
        self.assertEqual(received, (200, [("x-request-id", "mock-only")], b'{"a": 1}\r\n'))
        http_transport.assert_called_once_with(retries=0)
        self.assertFalse(client_type.call_args.kwargs["follow_redirects"])
        self.assertFalse(client_type.call_args.kwargs["trust_env"])
        self.assertEqual(client_type.call_args.kwargs["timeout"], 7)
        client.stream.assert_called_once()
        self.assertEqual(client.stream.call_args.args, ("POST", module.DEFAULT_BASE_URL + "/chat/completions"))
        self.assertEqual(client.stream.call_args.kwargs["content"], self.request())
        self.assertNotIn("json", client.stream.call_args.kwargs)
        self.assertEqual(client.stream.call_args.kwargs["headers"]["Authorization"], "Bearer " + self.key)
        self.assertEqual(client.stream.call_args.kwargs["headers"]["Accept-Encoding"], "identity")
        response.iter_raw.assert_called_once_with(chunk_size=65536)

    def test_response_cap_stops_stream_and_closes_both_resources_without_parsing_prefix(self):
        self.assertEqual(module.MAX_RESPONSE_BYTES, 16777216)
        with patch.object(module, "MAX_RESPONSE_BYTES", 64), patch("httpx.HTTPTransport"), \
             patch("httpx.Client") as client_type:
            client = client_type.return_value.__enter__.return_value
            stream = client.stream.return_value
            response = stream.__enter__.return_value
            response.status_code = 200
            response.iter_raw.return_value = iter([b"a" * 32, b"b" * 40, b"never consumed"])
            transport = module.httpx_transport(module.DEFAULT_BASE_URL, self.key)
            result = module.generate(self.request(), self.context, self.root / "large-stream", transport=transport, api_key=self.key)
            self.assertEqual(result["max_response_bytes"], 64)
        self.assertEqual(result["status"], "transport_error")
        self.assertEqual(result["error_type"], "ResponseTooLarge")
        self.assertEqual(result["partial_response_bytes"], 72)
        self.assertEqual(result["partial_response_sha256"], hashlib.sha256(b"a" * 32 + b"b" * 40).hexdigest())
        self.assertEqual(result["http_status"], 200)
        self.assertEqual(result["http_attempts"], 1)
        self.assertFalse(result["response_body_complete"])
        self.assertIsNone(result["tokens"])
        self.assertFalse((self.root / "large-stream/response.body").exists())
        self.assertFalse((self.root / "large-stream/candidate.json").exists())
        stream.__exit__.assert_called_once()
        client_type.return_value.__exit__.assert_called_once()
        self.assertEqual(next(response.iter_raw.return_value), b"never consumed")

    def test_injected_transport_obeys_the_same_response_byte_cap(self):
        with patch.object(module, "MAX_RESPONSE_BYTES", 64):
            result, transport, out = self.run_generation(raw=b"x" * 65)
        self.assertEqual(result["status"], "transport_error")
        self.assertEqual(result["error_type"], "ResponseTooLarge")
        self.assertEqual(result["partial_response_bytes"], 65)
        self.assertEqual(len(transport.calls), 1)
        self.assertFalse((out / "response.body").exists())
        self.assertIsNone(result["tokens"])


if __name__ == "__main__":
    unittest.main()
