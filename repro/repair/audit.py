"""Artifact-only repair audit. Nothing here imports or executes a policy/runner.

``expected`` is a trust input supplied by the frozen suite manifest and eligible
bootstrap artifact, NEVER reconstructed from the artifact being audited. Its
implementation hash binds the executor/checker/backend; logs are not a packet
capture or an independent reconstruction of physics. Unknown verdicts/costs
stay null. Provider model identity is provider-reported, not engine attestation.
"""
from __future__ import annotations

import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

from scripts.report_astra_suite import tracking_quality

MODEL = "gpt-6-astra"
MEMORY_MODEL = "IN_MEMORY_RECORDED_RESPONSES"
TOKENS = ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens")
INITIAL = ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images")
TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve", "PegTransfer", "NeedleRegrasp",
         "BiPegTransfer", "ECMReach", "MisOrient", "StaticTrack", "ActiveTrack")
IDENTITY = ("task", "seed", "case_id", "policy_sha256", "environment_identity",
            "observation_identity", "initial_identity", "source_bundle_sha256", "implementation_sha256")
SUBMIT_TOOL = {"type": "function", "function": {
    "name": "submit_candidate",
    "description": "Submit one diagnosis and complete replacement policy; the host supplies immutable provenance.",
    "parameters": {"type": "object", "additionalProperties": False, "properties": {
        "diagnosis": {"type": "string"},
        "cells": {"type": "array", "minItems": 1, "maxItems": 16, "items": {
            "type": "object", "additionalProperties": False,
            "properties": {"title": {"type": "string"}, "code": {"type": "string"}},
            "required": ["title", "code"]}},
        "finish": {"type": "object", "additionalProperties": False,
            "properties": {"status": {"type": "string", "enum": ["success", "failure", "stuck"]},
                           "summary": {"type": "string"}}, "required": ["status", "summary"]}},
        "required": ["diagnosis", "cells", "finish"]}}}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def constant(_):
        raise ValueError("non-finite JSON value")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def integer(value, name):
    need(type(value) is int and value >= 0, "invalid " + name)
    return value


def number(value, name, positive=False):
    need(type(value) in (int, float) and math.isfinite(value)
         and (value > 0 if positive else value >= 0), "invalid " + name)
    return value


def hash_value(value, name):
    need(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value), "invalid " + name)
    return value


class Reader:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.hashes = {}

    def raw(self, name):
        path = self.folder / name
        raw = path.read_bytes()
        self.hashes[name] = sha(raw)
        return raw

    def read(self, name, lines=False):
        raw = self.raw(name).decode("utf-8")
        return [strict_json(line) for line in raw.splitlines() if line.strip()] if lines else strict_json(raw)


def _finish(row, reader):
    row["evidence_sha256"] = dict(sorted(reader.hashes.items()))
    row["artifact_sha256"] = digest(row["evidence_sha256"])
    return row


def _watchdog(reader, expected, *, bootstrap=False):
    prefix = "" if bootstrap else "../"
    execution = reader.read(prefix + "execution.json")
    need(execution == expected["execution"], "external watchdog differs from frozen operation evidence")
    need(type(execution["timed_out"]) is bool and type(execution["exit_code"]) is int,
         "missing external process terminal")
    need(type(execution["pid"]) is int and execution["pid"] > 0, "missing external child PID")
    number(execution["wall_s"], "external wall time")
    process = reader.read(prefix + "process.json")
    need(process == expected["process"], "process launch intent differs from frozen operation")
    if not bootstrap:
        need(process["spec_sha256"] == digest(process["spec"]), "process spec checksum differs")
        need(process["manifest_sha256"] == execution["manifest_sha256"]
             and process["spec"]["operation_id"] == execution["operation_id"], "process/watchdog identity differs")
        need(process["spec"]["expected_sha256"] == digest({k: v for k, v in expected.items()
              if k not in ("request_bytes", "execution", "process")}), "process did not bind the frozen expected contract")
        need(process["spec"]["outer_timeout_s"] == (930 if "context" in expected else 150), "process watchdog budget differs")
    # A caller may bind operation-specific identifiers without imposing a schema
    # on historical offline launch records.
    for key in ("manifest_sha256", "spec_sha256", "operation_id"):
        if key in expected and key != "spec_sha256":
            need((process.get(key) or process.get("spec", {}).get(key)) == expected[key] and execution.get(key) == expected[key],
                 "external process identity differs: " + key)
    if "outer_timeout_s" in expected:
        number(expected["outer_timeout_s"], "outer timeout", positive=True)
    return execution


def _usage(payload):
    usage = payload.get("usage")
    need(type(usage) is dict, "missing provider usage")
    values = {target: integer(usage.get(source), "provider " + source) for target, source in (
        ("input_tokens", "prompt_tokens"), ("output_tokens", "completion_tokens"), ("total_tokens", "total_tokens"))}
    need(values["total_tokens"] == values["input_tokens"] + values["output_tokens"], "provider token total differs")
    for target, section, field, maximum in (
            ("cached_input_tokens", "prompt_tokens_details", "cached_tokens", "input_tokens"),
            ("reasoning_output_tokens", "completion_tokens_details", "reasoning_tokens", "output_tokens")):
        detail = usage.get(section)
        need(detail is None or type(detail) is dict, "invalid provider detail")
        value = detail.get(field) if detail is not None else None
        need(value is None or type(value) is int and 0 <= value <= values[maximum], "invalid provider detail token count")
        values[target] = value
    return values


def _candidate(raw):
    """Independent structural/compile check; the frozen native checker is also
    bound through implementation and validation evidence, not imported here.
    This is deliberately not advertised as a new complete Python sandbox.
    """
    fields = {"schema", "task", "source_bundle_sha256", "parent_policy_sha256", "cells", "finish"}
    need(type(raw) is dict and set(raw) in (fields, fields | {"candidate_sha256"}), "candidate fields differ")
    need(raw["schema"] == "pyrua-surrol-repair-policy-v1" and raw["task"] in TASKS, "candidate schema/task differs")
    for key in ("source_bundle_sha256", "parent_policy_sha256"):
        hash_value(raw[key], key)
    need(type(raw["cells"]) is list and 1 <= len(raw["cells"]) <= 16, "candidate cell count differs")
    for cell in raw["cells"]:
        need(type(cell) is dict and set(cell) == {"title", "code"}, "candidate cell fields differ")
        need(all(type(cell[k]) is str and cell[k].strip() for k in cell), "empty candidate cell")
        tree = ast.parse(cell["code"], mode="exec")
        compile(tree, "<audited-candidate>", "exec", dont_inherit=True)
    finish = raw["finish"]
    need(type(finish) is dict and set(finish) == {"status", "summary"}, "candidate finish fields differ")
    need(finish["status"] in ("success", "failure", "stuck") and type(finish["summary"]) is str
         and finish["summary"].strip(), "candidate finish invalid")
    measured = digest({k: v for k, v in raw.items() if k != "candidate_sha256"})
    need("candidate_sha256" not in raw or raw["candidate_sha256"] == measured, "candidate checksum differs")
    return {**raw, "candidate_sha256": measured}


def _access_flags(candidate):
    # Only definite violations of the frozen access contract are labelled here.
    # Ordinary execution errors and printed strings are not access violations.
    forbidden = {"open", "exec", "eval", "compile", "getattr", "setattr", "delattr", "globals", "locals",
                 "vars", "__import__", "backend", "ledger", "toolkit", "env", "host", "workspace",
                 "source_bundle", "manifest", "metadata", "case_id", "trajectory_seed"}
    modules = {"os", "sys", "subprocess", "socket", "requests", "urllib", "http", "importlib", "builtins", "ctypes", "pickle"}
    flags = []
    for index, cell in enumerate(candidate["cells"]):
        for node in ast.walk(ast.parse(cell["code"])):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and (node.id in forbidden or node.id.startswith("__")):
                flags.append({"cell": index, "kind": "forbidden_name", "name": node.id})
            if isinstance(node, ast.Attribute) and (node.attr.startswith("_") or node.attr in forbidden
                                                   or not isinstance(node.ctx, ast.Load)):
                flags.append({"cell": index, "kind": "forbidden_attribute", "name": node.attr})
            imports = ([a.name for a in node.names] if isinstance(node, ast.Import) else
                       [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            if any(name.split(".")[0] in modules for name in imports):
                flags.append({"cell": index, "kind": "forbidden_import"})
    return flags


def _submission(payload, context):
    choices = payload.get("choices")
    need(type(choices) is list and len(choices) == 1 and type(choices[0]) is dict, "expected exactly one completion")
    message = choices[0].get("message")
    need(type(message) is dict and message.get("role") == "assistant", "missing assistant submission")
    calls = message.get("tool_calls")
    need(type(calls) is list and len(calls) == 1, "expected exactly one submit_candidate call")
    call = calls[0]
    need(type(call) is dict and call.get("type") == "function", "submission call type differs")
    function = call.get("function")
    need(type(function) is dict and function.get("name") == "submit_candidate"
         and type(function.get("arguments")) is str, "submission function differs")
    submitted = strict_json(function["arguments"])
    need(type(submitted) is dict and set(submitted) == {"diagnosis", "cells", "finish"}, "submission fields differ")
    need(type(submitted["diagnosis"]) is str and submitted["diagnosis"].strip(), "empty diagnosis")
    candidate = _candidate({"schema": "pyrua-surrol-repair-policy-v1", **context,
                            "cells": submitted["cells"], "finish": submitted["finish"]})
    return submitted["diagnosis"], candidate


def audit_generation(folder, expected):
    """Audit one exact frozen request and its original provider response.

    Required expected: context, request_bytes (bytes), request_sha256,
    implementation_sha256, generator_source_sha256 (or implementation object),
    execution, model, reasoning_effort, max_tokens. Transport failure may have a
    valid failure record but unknown cost; it never supplies a usable candidate.
    """
    reader = Reader(folder)
    row = {"valid": False, "status": "missing", "errors": [], "artifact_ref": str(Path(folder)),
           "usable_candidate": False, "candidate": None, "candidate_sha256": None,
           "tokens": None, "provider_usage": None, "cost_known": False, "http_attempts": None,
           "http_status": None, "response_model": None, "failure_kind": None, "policy_violation": False}
    try:
        execution = _watchdog(reader, expected)
        if execution["timed_out"]:
            row.update(status="outer_timeout", failure_kind="infrastructure")
            raise ValueError("outer timeout has no complete candidate or cost evidence")
        need(execution["exit_code"] in (0, 2), "generation process infrastructure failure")
        raw = expected["request_bytes"]
        need(type(raw) is bytes and 0 < len(raw) <= 128000, "invalid frozen request bytes")
        need(sha(raw) == expected["request_sha256"], "frozen request checksum differs")
        need(reader.raw("request.body.json") == raw, "archived request differs from frozen bytes")
        request = strict_json(raw.decode("utf-8"))
        need(expected["model"] == MODEL and expected["reasoning_effort"] == "high" and expected["max_tokens"] == 8192,
             "unreviewed generation model/budget")
        need(all(request.get(k) == expected[k] for k in ("model", "reasoning_effort", "max_tokens"))
             and type(request["max_tokens"]) is int, "request model/budget differs")
        need(request.get("tools") == [SUBMIT_TOOL] and request.get("tool_choice") == {
            "type": "function", "function": {"name": "submit_candidate"}}, "request submission schema differs")
        need(request.get("stream", False) is False and "stream_options" not in request and type(request.get("n", 1)) is int
             and request.get("n", 1) == 1 and not {"max_completion_tokens", "functions", "function_call"}.intersection(request),
             "request has conflicting controls")
        need(type(request.get("messages")) is list and request["messages"], "missing frozen prompt")
        context = expected["context"]
        need(type(context) is dict and set(context) == {"task", "source_bundle_sha256", "parent_policy_sha256"}
             and context["task"] in TASKS, "invalid frozen context")
        for key in ("source_bundle_sha256", "parent_policy_sha256"):
            hash_value(context[key], key)
        record = reader.read("result.json")
        row["status"] = record["status"]
        need(record["schema"] == "pyrua-surrol-repair-generation-v1", "generation schema differs")
        need(reader.read("claim.json") == {"request_sha256": sha(raw), "context_sha256": digest(context)}, "generation claim differs")
        need(record["context"] == context and record["context_sha256"] == digest(context), "generation context differs")
        need(record["request_sha256"] == sha(raw) and record["request_bytes"] == len(raw)
             and record["request_body_archived"] is True, "generation request record differs")
        hash_value(expected["implementation_sha256"], "implementation identity")
        generator = expected.get("generator_source_sha256")
        if "implementation" in expected:
            need(digest(expected["implementation"]) == expected["implementation_sha256"], "expected implementation checksum differs")
            generator = expected["implementation"]["repair_sources"]["files"]["repro/repair/generation.py"]
        need(record["generator_source_sha256"] == hash_value(generator, "generator source"), "generator implementation differs")
        need(record["requested_model"] == MODEL and record["reasoning_effort"] == "high" and record["max_tokens"] == 8192
             and record["automatic_retries"] == 0 and record["max_request_bytes"] == 128000
             and record["max_response_bytes"] == 16 * 1024 * 1024, "generation protocol differs")
        need(record["transport_kind"] == expected.get("transport_kind", "httpx_network"), "generation transport differs")
        command = expected["process"]["spec"]["command"]
        need("--base-url" in command and command.index("--base-url") + 1 < len(command), "frozen generation endpoint missing")
        need(record["endpoint"] == command[command.index("--base-url") + 1].rstrip("/") + "/chat/completions",
             "generation endpoint differs from frozen launch")
        number(record["wall_s"], "generation wall time")
        number(record["timeout_s"], "generation timeout", positive=True)
        need(record["timeout_s"] == 900, "generation timeout differs from frozen protocol")
        attempts = integer(record["http_attempts"], "HTTP attempts")
        need(attempts == 1, "generation must contain one attempted request")
        row.update(http_attempts=attempts, http_status=record["http_status"], wall_s=record["wall_s"])
        if record["status"] == "transport_error":
            need(execution["exit_code"] == 2 and record["error_stage"] == "transport"
                 and not record["response_body_complete"] and not record["response_body_archived"]
                 and record["tokens"] is None and record["provider_usage"] is None
                 and record["usable_candidate"] is False and record["candidate_sha256"] is None
                 and not (reader.folder / "candidate.json").exists()
                 and not (reader.folder / "response.body").exists(), "transport failure contradicts artifacts")
            row.update(valid=True, failure_kind="transport", status="transport_error")
            return _finish(row, reader)
        raw_response = reader.raw("response.body")
        need(record["response_body_archived"] is True and record["response_body_complete"] is True,
             "original response body is incomplete")
        metadata = reader.read("response.metadata.json")
        need(metadata["status"] == record["http_status"] and type(metadata["status"]) is int
             and 100 <= metadata["status"] <= 599, "HTTP status differs")
        need(record["response_sha256"] == metadata["body_sha256"] == sha(raw_response)
             and record["response_bytes"] == metadata["body_bytes"] == len(raw_response), "response bytes/checksum differ")
        need(len(raw_response) <= 16 * 1024 * 1024, "response cap exceeded")
        need(record["provider_reply_received"] is (metadata["status"] == 200), "provider receipt status differs")
        need(all(h.get("name", "").lower() not in ("authorization", "cookie", "set-cookie")
                 for h in metadata["safe_headers"]), "unsafe metadata header")
        allowed_headers = {"content-type", "content-encoding", "date", "retry-after", "x-request-id",
                           "request-id", "openai-request-id", "x-openai-request-id"}
        need(all(h.get("name") in allowed_headers for h in metadata["safe_headers"]), "non-allowlisted response header")
        need(all(h.get("value", "identity").lower() == "identity" for h in metadata["safe_headers"]
                 if h["name"] == "content-encoding"), "encoded response cannot be parsed as raw JSON")
        ids = [h for h in metadata["safe_headers"] if h["name"] in allowed_headers - {
            "content-type", "content-encoding", "date", "retry-after"} and "value" in h]
        need(record["provider_request_ids"] == ids, "provider request IDs differ from metadata")
        payload = None
        try:
            payload = strict_json(raw_response.decode("utf-8"))
            need(type(payload) is dict, "provider body is not an object")
        except (ValueError, UnicodeError):
            need(record["status"] == ("integrity_error" if metadata["status"] == 200 else "http_error")
                 and record["error_stage"] == "provider_json" and record["tokens"] is None
                 and record["provider_usage"] is None and record["response_model"] is None
                 and record["response_id"] is None and record["usable_candidate"] is False
                 and record["candidate_sha256"] is None and execution["exit_code"] == 2
                 and not (reader.folder / "candidate.json").exists(),
                 "invalid provider JSON contradicts generation record")
            row.update(valid=metadata["status"] != 200, failure_kind="http" if metadata["status"] != 200 else "protocol",
                       status=record["status"])
            return _finish(row, reader)
        returned_model = payload.get("model") if type(payload.get("model")) is str else None
        response_id = payload.get("id") if type(payload.get("id")) is str else None
        need(record["response_id"] == response_id, "provider response ID differs")
        usage = payload.get("usage") if type(payload.get("usage")) is dict else None
        need(record["response_model"] == returned_model and record["provider_usage"] == usage, "provider identity/usage record differs")
        row.update(response_model=returned_model, provider_usage=usage)
        try:
            tokens = _usage(payload)
        except ValueError:
            tokens = None
        need(record["tokens"] == tokens, "normalized provider usage differs")
        row.update(tokens=tokens, cost_known=tokens is not None)
        if metadata["status"] != 200:
            need(record["status"] == "http_error" and record["usable_candidate"] is False
                 and record["candidate_sha256"] is None and execution["exit_code"] == 2,
                 "HTTP failure contradicts candidate record")
            need(not (reader.folder / "candidate.json").exists(), "HTTP failure has a candidate")
            row.update(valid=True, failure_kind="http")
            return _finish(row, reader)
        need(returned_model == MODEL, "provider-reported model differs")
        need(tokens is not None, "provider usage is missing or inconsistent")
        try:
            diagnosis, candidate = _submission(payload, context)
        except (ValueError, SyntaxError, TypeError, KeyError) as exc:
            need(record["status"] == "invalid_candidate" and record["error_stage"] == "candidate_parse_or_validation"
                 and record["usable_candidate"] is False and record["candidate_sha256"] is None
                 and execution["exit_code"] == 2 and not (reader.folder / "candidate.json").exists(),
                 "invalid submission contradicts candidate record")
            row.update(valid=True, failure_kind="format", rejection_verified=True, rejection_reason=type(exc).__name__)
            return _finish(row, reader)
        flags = _access_flags(candidate)
        if record["status"] == "invalid_candidate":
            need(record["usable_candidate"] is False and record["candidate_sha256"] is None
                 and record["error_stage"] == "candidate_parse_or_validation"
                 and execution["exit_code"] == 2 and not (reader.folder / "candidate.json").exists(), "rejected candidate record differs")
            # The full frozen checker is stronger than this independent parser.
            # Rejected output never becomes usable merely because it compiles.
            row.update(valid=True, failure_kind="static_rejection", policy_violation=bool(flags),
                       rejection_verified=bool(flags), static_access_flags=flags)
            return _finish(row, reader)
        need(record["status"] == "valid_candidate" and execution["exit_code"] == 0
             and record["usable_candidate"] is True and record["candidate_sha256"] == candidate["candidate_sha256"],
             "valid submission contradicts generation record")
        need(reader.read("candidate.json") == candidate, "candidate differs from original submitted arguments")
        need(reader.read("diagnosis.json") == {"diagnosis": diagnosis}, "diagnosis differs from submitted arguments")
        need(not flags, "candidate contains definite access violations")
        row.update(valid=True, usable_candidate=True, candidate=candidate,
                   candidate_sha256=candidate["candidate_sha256"], failure_kind=None)
    except (OSError, ValueError, KeyError, TypeError, IndexError, SyntaxError, RecursionError) as exc:
        row["errors"].append(str(exc))
        row["usable_candidate"] = False
        row["candidate"] = None
        if row["status"] != "outer_timeout":
            row["status"] = "incomplete_or_invalid"
    return _finish(row, reader)


def _responses(candidate):
    calls = [("python", {"code": c["code"]}) for c in candidate["cells"]] + [("finish", candidate["finish"])]
    return [{"role": "assistant", "content": None, "tool_calls": [{
        "id": f"repair_{candidate['candidate_sha256'][:16]}_{i:02d}", "type": "function",
        "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False, sort_keys=True,
                                                             separators=(",", ":"), allow_nan=False)}}]}
        for i, (name, args) in enumerate(calls, 1)]


def _basename(location):
    need(type(location) is str, "invalid image path")
    name = location.replace("\\", "/").rsplit("/", 1)[-1]
    need(name not in ("", ".", ".."), "invalid image basename")
    return name


def _initial(reader, result, expected):
    evidence = {}
    for name, key in zip(("scene", "observation", "trajectory"), INITIAL[:3]):
        value = reader.read("host_diagnostics/" + name + ".json")
        need(value is not None or name == "trajectory", "missing initial " + name)
        measured = digest(value) if value is not None else None
        need(result[key] == measured, "initial " + name + " checksum differs")
        evidence[key] = measured
        if name == "scene":
            need(value["task"] == expected["task"] and value["seed"] == expected["seed"], "initial scene case differs")
        if name == "trajectory":
            if expected["task"] == "ActiveTrack":
                need(type(value) is dict and value["trajectory_seed"] == expected["seed"]
                     and value["seed_none_redirected"] is True, "trajectory seed/pinning differs")
            else:
                need(value is None, "unexpected trajectory")
    card = reader.read("card.json")
    ordered = []
    images = []
    for name, location in card["images"].items():
        measured = sha(reader.raw("card/" + _basename(location)))
        images.append({"name": name, "sha256": measured})
        ordered.append(measured)
    evidence["initial_images"] = sorted(images, key=lambda i: i["name"])
    need(evidence["initial_images"] == result["initial_images"], "initial images checksum differs")
    need(evidence == expected["initial"] and digest(evidence) == expected["initial_identity"],
         "initial state differs from frozen bootstrap case")
    return evidence, ordered


def _lineage(reader, expected, result):
    candidate = _candidate(reader.read("candidate.json"))
    need(candidate == expected["candidate"] and candidate["candidate_sha256"] == expected["policy_sha256"], "candidate differs from frozen policy")
    ancestors = expected["ancestors"]
    need(type(ancestors) is list, "missing frozen ancestry")
    source = expected["source_policy"]
    parent = candidate["parent_policy_sha256"]
    seen = {candidate["candidate_sha256"]}
    for raw in ancestors:
        ancestor = _candidate(raw)
        need(raw == ancestor and ancestor["task"] == expected["task"]
             and ancestor["source_bundle_sha256"] == expected["source_bundle_sha256"], "ancestor identity differs")
        need(ancestor["candidate_sha256"] not in seen and parent == ancestor["candidate_sha256"], "ancestry is missing, unordered or cyclic")
        seen.add(parent)
        parent = ancestor["parent_policy_sha256"]
    need(parent == digest(source), "ancestry does not reach the full original source policy")
    need(candidate["task"] == expected["task"] and candidate["source_bundle_sha256"] == expected["source_bundle_sha256"], "candidate source/task differs")
    lineage = reader.read("lineage.json")
    representation = "candidate_policy" if ancestors else "unchanged_source_policy_object"
    bound = {"schema": "pyrua-surrol-repair-lineage-v1", "candidate_sha256": candidate["candidate_sha256"],
             "source_bundle_sha256": expected["source_bundle_sha256"], "root_policy_sha256": digest(source),
             "ancestors": ancestors, "order": "direct_parent_toward_P0", "parent_representation": representation}
    need(all(lineage.get(k) == v for k, v in bound.items()), "lineage artifact differs")
    need(result["lineage_sha256"] == digest(lineage) and result["parent_representation"] == representation
         and result["parent_policy_sha256"] == candidate["parent_policy_sha256"], "result lineage differs")
    need(reader.read("attempt.json") == {"candidate_sha256": candidate["candidate_sha256"],
         "source_bundle_sha256": expected["source_bundle_sha256"], "seed": expected["seed"],
         "implementation_sha256": expected["implementation_sha256"]}, "episode exclusive claim differs")
    implementation = reader.read("implementation.json")
    need(digest(implementation) == expected["implementation_sha256"], "episode implementation differs")
    if "implementation" in expected:
        need(implementation == expected["implementation"], "implementation snapshot differs")
    # Historical v1 implementation snapshots did not contain this field. Bind
    # newer validation claims to the frozen implementation, never to whichever
    # candidate checker happens to be installed on the reporting machine.
    checker_version = implementation.get("static_checker_version", "repair-static-v1")
    need(checker_version in ("repair-static-v1", "repair-static-v2"),
         "unsupported frozen static checker version")
    validation = reader.read("validation.json")
    need(validation == result["validation"] and validation["schema"] == "pyrua-surrol-repair-static-check-v1"
         and validation["checker_version"] == checker_version and validation["compile_passed"] is True
         and validation["candidate_checks_passed"] is True and validation["native_audit_flags"] == [],
         "candidate static validation did not pass")
    responses = _responses(candidate)
    need(reader.read("candidate_responses.json") == responses, "candidate replay sequence differs")
    return responses, _access_flags(candidate)


def _native(reader, result, responses, protocol, initial_images):
    generation = reader.read("native_replay/generation.json")
    need(generation == result["native_dispatch"] and generation["status"] == result["status"], "native dispatch snapshot differs")
    need(generation["model"] == MEMORY_MODEL and generation["models"] == [MEMORY_MODEL], "native dispatch model differs")
    need(generation["runtime"] == "openai" and generation["base_url"] == "http://unused.invalid/v1",
         "native dispatch runtime/endpoint differs")
    need(generation["returncode"] == {"completed": 0, "timeout": None, "malformed": 2}[result["status"]],
         "native terminal code differs")
    need(all(integer(generation[key], key) == 0 for key in TOKENS), "native dispatch has provider tokens")
    for key in ("model", "max_turns", "max_tokens", "tool_choice", "nudges", "retries"):
        need(key in generation["options"] and generation["options"][key] == protocol[key], "native option differs: " + key)
    need(generation["options"]["extra_body"] == {} and generation["options"]["temperature"] is None
         and generation["options"]["image_max_side"] == 0, "unreviewed native dispatch options")
    dispatch = reader.read("dispatch.jsonl", True)
    consumed = integer(result["recorded_responses_consumed"], "recorded dispatch count")
    need(result["recorded_responses_available"] == len(responses) and consumed <= len(responses), "recorded sequence length differs")
    need([d["index"] for d in dispatch] == list(range(1, consumed + 1)), "dispatch indices/count differ")
    for message, entry in zip(responses, dispatch):
        need(entry["source_response_sha256"] == digest(message) and entry["usage"] == {
            "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}, "dispatch response/usage differs")
    messages = reader.read("native_replay/messages.json")
    events = reader.read("native_replay/openai_events.jsonl", True)
    need(generation["messages"] == len(messages), "native message count differs")
    need(messages and messages[0].get("role") == "user", "missing replay initial message")
    prompt = reader.raw("replay_prompt.txt").decode("utf-8")
    if "runtime_prompt_sha256" in result:
        need(sha(prompt.encode("utf-8")) == result["runtime_prompt_sha256"], "replay prompt checksum differs")
    content = messages[0]["content"]
    refs = []
    if type(content) is str:
        need(content == prompt, "replay prompt differs")
    else:
        need(type(content) is list and content and content[0] == {"type": "text", "text": prompt}
             and all(p.get("type") == "image_ref" for p in content[1:]), "replay initial envelope differs")
        refs = [p["image_ref"] for p in content[1:]]
    measured = [sha(reader.raw("native_replay/images/" + _basename(ref))) for ref in refs]
    need(measured == initial_images, "native initial images differ from bootstrap")
    assistants = [m for m in messages if m.get("role") == "assistant"]
    need(assistants == responses[:consumed], "native assistant sequence differs from complete candidate prefix")
    need(all(m.get("role") in ("user", "assistant", "tool") for m in messages), "unexpected replay message role")
    requests = [e for e in events if e.get("type") == "request"]
    replies = [e for e in events if e.get("type") == "assistant"]
    tool_events = [e for e in events if e.get("type") == "tool"]
    need(generation["requests"] == len(requests) == len(replies) == len(assistants) == consumed, "native logical dispatch counts differ")
    need(all(e["status_code"] == 200 and e["ok"] is True and e.get("attempt", 1) == 1 for e in requests), "native request failure/retry")
    need(all(e["usage"] == {"prompt": 0, "completion": 0, "cached": 0, "reasoning": 0} for e in replies), "native reply token usage differs")
    for message, event in zip(assistants, replies):
        need(event["tool_calls"] == [c["function"]["name"] for c in message.get("tool_calls") or []], "assistant event tool names differ")
    calls = [c for m in assistants for c in m.get("tool_calls") or []]
    expected_event_types = [kind for m in assistants for kind in
                            ["request", "assistant"] + ["tool"] * len(m.get("tool_calls") or [])]
    need([e.get("type") for e in events] == expected_event_types, "native event ordering differs")
    need(dict(Counter(c["function"]["name"] for c in calls)) == generation["tool_calls"], "native requested tool counts differ")
    need(generation["request_profile"] == [0] * consumed and generation["errors"] == []
         and generation["compactions"] == 0 and generation["max_turns_hit"] is False,
         "native dispatch profile/errors differ")
    ids = [c["id"] for c in calls]
    tool_messages = [m for m in messages if m.get("role") == "tool"]
    need(len(set(ids)) == len(ids) and ids == [m["tool_call_id"] for m in tool_messages]
         == [e["call_id"] for e in tool_events], "native tool IDs differ")
    turns = reader.read("tool_turns.json")
    ledger = reader.read("calls.jsonl", True)
    need([r["index"] for r in ledger] == list(range(len(ledger))) and len(ledger) == result["primitive_calls"], "ledger indices/count differ")
    need(all(type(r["stateful"]) is bool for r in ledger)
         and sum(r["stateful"] for r in ledger) == result["stateful_primitive_calls"], "ledger stateful count differs")
    steps = integer(result["env_steps"], "environment steps")
    need(sum(integer(r.get("env_steps") or 0, "ledger steps") for r in ledger) == steps, "ledger step sum differs")
    need(sum(integer(t.get("env_steps") or 0, "turn steps") for t in turns) == steps, "tool turn step sum differs")
    need(len(turns) == generation["turns"] and [t["index"] for t in turns] == list(range(len(turns))), "tool turn count/index differs")
    # The repair format submits only valid python/finish calls, one per reply.
    # Historical P0 may have rejected/unknown calls without an executed turn.
    executed = []
    for event, message, call in zip(tool_events, tool_messages, calls):
        arguments = call["function"].get("arguments")
        try:
            parsed = arguments if type(arguments) is dict else {} if arguments is None or arguments == "" else json.loads(arguments)
        except (ValueError, TypeError):
            parsed = None
        if type(parsed) is dict:
            executed.append((event, message, call))
    need([t["tool"] for t in turns] == [event["tool"] for event, _, _ in executed], "executed turn/tool sequence differs")
    need(all(type(t["ok"]) is bool and t["ok"] is e["ok"] for t, (e, _, _) in zip(turns, executed)),
         "tool turn status differs from event")
    need(sum(t["tool"] != "finish" for t in turns) == result["interface_calls_executed"]
         and sum(t["tool"] == "finish" for t in turns) == result["finish_calls_executed"], "executed tool counts differ")
    exceptions, access = [], []
    for index, (event, message, call) in enumerate(zip(tool_events, tool_messages, calls)):
        need(event["tool"] == call["function"]["name"] and type(event["ok"]) is bool, "tool event name/status differs")
        payload = strict_json(message["content"])
        need(type(payload) is dict, "invalid native tool feedback")
        need(event["ok"] is ("error" not in payload), "tool event status differs from actual feedback")
        feedback = payload.get("feedback", {})
        need(type(feedback) is dict, "invalid Python feedback")
        exception = feedback.get("exception") or payload.get("exception")
        if exception:
            exceptions.append({"tool_index": index, "exception": exception})
            if type(exception) is str and exception.startswith("SandboxError:") and "may not be used by policy code" in exception:
                access.append({"tool_index": index, "field": "native_sandbox_rejection", "exception": exception})
        for field in ("sandbox_flags", "audit_flags"):
            if feedback.get(field) or payload.get(field):
                access.append({"tool_index": index, "field": field, "flags": feedback.get(field) or payload.get(field)})
        if payload.get("error") == "sandbox_violation" or feedback.get("error") == "sandbox_violation":
            access.append({"tool_index": index, "field": "sandbox_violation"})
        if event["tool"] == "finish" and event["ok"]:
            args = strict_json(call["function"]["arguments"])
            expected_finish = {"status": str(args.get("status", "")), "summary": str(args.get("summary", ""))}
            if "environment_terminated" in payload:
                need(type(payload["environment_terminated"]) is bool, "invalid finish termination marker")
                expected_finish["environment_terminated"] = payload["environment_terminated"]
            need(result["finish"] == expected_finish and payload.get("status") == expected_finish["status"]
                 and payload.get("summary") == expected_finish["summary"], "finish artifact differs from actual call")
    for turn in turns:
        if turn.get("sandbox_flags"):
            access.append({"turn": turn["index"], "flags": turn["sandbox_flags"]})
    finish = result["finish"]
    need(finish is None or type(finish) is dict and any(t["tool"] == "finish" for t in turns), "finish without executed call")
    if consumed < len(responses):
        no_tools_stop = bool(assistants and not assistants[-1].get("tool_calls") and protocol["nudges"] == 0)
        need(finish is not None or result["status"] in ("timeout", "malformed") or no_tools_stop, "unexplained candidate sequence truncation")
    # Walk the entire transcript, not filtered subsequences: no inserted or
    # reordered user/tool messages can silently enter the replay context.
    position, tool_index = 1, 0
    for assistant in assistants:
        request_index = sum(m.get("role") == "assistant" for m in messages[:position])
        need(requests[request_index]["messages"] == position, "native request context length differs")
        need(position < len(messages) and messages[position] == assistant, "assistant transcript ordering differs")
        position += 1
        sources, batch_images = [], 0
        for call in assistant.get("tool_calls") or []:
            need(position < len(messages) and messages[position] == tool_messages[tool_index], "tool transcript ordering differs")
            payload = strict_json(messages[position]["content"])
            count = integer(tool_events[tool_index].get("images", 0), "tool images")
            if count:
                labels = payload.get("images") or []
                names = []
                for i in range(count):
                    label = labels[i] if i < len(labels) else f"image_{i}"
                    names.append(label if label.endswith(".png") else label + ".png")
                sources.append(f"{call['id']} ({', '.join(names)})")
                batch_images += count
            position += 1
            tool_index += 1
        if batch_images:
            need(position < len(messages) and messages[position].get("role") == "user", "missing native tool images")
            parts = messages[position]["content"]
            text = "Images returned by tool call " + "; ".join(sources) + "; they are not part of the text result."
            need(type(parts) is list and len(parts) == batch_images + 1 and parts[0] == {"type": "text", "text": text}
                 and all(p.get("type") == "image_ref" for p in parts[1:]), "unexpected replay user/image message")
            for part in parts[1:]:
                reader.raw("native_replay/images/" + _basename(part["image_ref"]))
            position += 1
    need(position == len(messages), "extra replay message")
    need(generation["images_sent"] == len(initial_images) + sum(integer(e.get("images", 0), "tool images") for e in tool_events)
         and generation["options"]["images"] == len(initial_images), "native image count differs")
    return {"recorded_dispatches": consumed, "env_steps": steps, "policy_exceptions": exceptions,
            "policy_exception": bool(exceptions), "runtime_access_flags": access, "ledger": ledger}


def audit_episode(folder, expected):
    """Audit candidate execution or unchanged offline bootstrap artifacts.

    ``initial`` must be the previously frozen bootstrap case for this task/seed;
    ``source_policy`` is the full original bundle policy, not just responses.
    Bootstrap additionally requires eligible_row/eligible_row_sha256 and the
    original cohort label. Confirmation reruns cannot enter this path.
    """
    reader = Reader(folder)
    row = {k: expected.get(k) for k in IDENTITY}
    row.update(valid=False, status="missing", native_status=None, environment_success=None,
               env_steps=None, wall_s=None, finish_status=None, errors=[], artifact_ref=str(Path(folder)),
               evaluation_model_calls=None, evaluation_tokens=None, network_requests=None,
               policy_violation=False, access_violation=False, policy_exception=False, policy_exceptions=[])
    try:
        # Expand the suite's explicit eligible trust input, never result.json.
        if expected.get("kind") == "bootstrap" and expected.get("eligible_ref") is not None:
            case = expected["eligible_ref"]
            expected = {**expected, **{k: case[k] for k in
                ("cohort", "eligible_row", "eligible_row_sha256", "execution", "process")}}
        need(expected["kind"] in ("bootstrap", "candidate") and expected["task"] in TASKS
             and type(expected["seed"]) is int and 0 <= expected["seed"] < 40, "case is outside the frozen development pool")
        for key in IDENTITY[3:]:
            hash_value(expected[key], "frozen " + key)
        need(digest(expected["implementation"]) == expected["implementation_sha256"], "frozen implementation checksum differs")
        need(expected["environment_identity"] == digest(expected["implementation"]["frozen_dependencies"]),
             "environment identity does not bind frozen evaluator/dependencies")
        need(expected["observation_identity"] == digest({k: expected["source_policy"]["execution"][k]
             for k in ("feedback", "images", "tool_choice", "nudges")}), "observation identity does not bind source execution")
        need(type(expected["case_id"]) is str and expected["case_id"], "missing frozen case ID")
        need(expected["max_episode_steps"] == (500 if expected["task"] == "ActiveTrack" else 50)
             and expected["offline_budget_s"] == 120, "unreviewed episode horizon/budget")
        bootstrap = expected["kind"] == "bootstrap"
        execution = _watchdog(reader, expected, bootstrap=bootstrap)
        if execution["timed_out"]:
            row["status"] = "outer_timeout"
            raise ValueError("outer timeout supplies no verified environment verdict or complete cost")
        need(execution["exit_code"] == 0, "episode process infrastructure failure")
        result = reader.read("result.json")
        row["native_status"] = result["status"]
        source = expected["source_policy"]
        need(source["task"] == expected["task"], "source policy task differs")
        need(result["schema"] == ("pyrua-surrol-offline-episode-v1" if bootstrap else "pyrua-surrol-repair-episode-v1"), "episode schema differs")
        for key in ("task", "seed", "max_episode_steps", "offline_budget_s"):
            need(result[key] == expected[key], "result differs from frozen " + key)
        need(result["split"] == "development" and result["development_stratum"] == (
            "seen_source_seed" if expected["seed"] == 0 else "other_development_seed"), "development stratum differs")
        need(result["source_cell_id"] == source["source_cell_id"] and result["source_development_cost_ref"] == "bundle.source_development_cost"
             and "source_development_cost" not in result, "source attribution/cost differs")
        static_flags = []
        if bootstrap:
            cohort = "original_source0" if expected["seed"] == 0 else "original_dev1_9" if expected["seed"] < 10 else "original_headroom10_39"
            need(expected["cohort"] == cohort and expected["source_protocol_kind"] == "offline", "ineligible bootstrap cohort/protocol")
            eligible = expected["eligible_row"]
            need(digest(eligible) == expected["eligible_row_sha256"] and eligible["valid"] is True, "eligible bootstrap evidence differs")
            need(eligible["task"] == expected["task"] and eligible["seed"] == expected["seed"], "eligible bootstrap case differs")
            need(eligible["initial_evidence"] == expected["initial"], "eligible initial evidence differs")
            for name, measured in eligible["evidence_sha256"].items():
                need(not Path(name).is_absolute() and ".." not in Path(name).parts, "unsafe eligible evidence path")
                need(sha(reader.raw(name)) == measured, "original eligible artifact changed: " + name)
            need(expected["candidate"] is None and expected["ancestors"] == []
                 and expected["policy_sha256"] == digest(source), "bootstrap P0 was rewritten")
            need(result["bundle_sha256"] == expected["source_bundle_sha256"], "bootstrap source bundle differs")
            responses = source["responses"]
            need(source["response_sequence_sha256"] == digest(responses), "source response checksum differs")
        else:
            need(result["candidate_sha256"] == expected["policy_sha256"] and result["source_bundle_sha256"] == expected["source_bundle_sha256"]
                 and result["implementation_sha256"] == expected["implementation_sha256"], "candidate result identity differs")
            responses, static_flags = _lineage(reader, expected, result)
            need(result["candidate_generation_cost"] is None, "episode invented candidate generation cost")
        need(result["response_sequence_sha256"] == digest(responses), "episode response sequence checksum differs")
        need(result["status"] in ("completed", "timeout", "malformed") and result["error"] is None, "incomplete native terminal")
        need(type(result["environment_success"]) is bool, "backend verdict is not boolean")
        need(all(integer(result[key], key) == 0 for key in ("evaluation_model_calls", "evaluation_tokens", "network_requests")), "nonzero evaluation API use")
        protocol = reader.read("protocol.json")
        need(protocol == result["protocol"], "protocol snapshot differs")
        bound = {"schema": "pyrua-surrol-offline-protocol-v1" if bootstrap else "pyrua-surrol-repair-protocol-v1",
                 "task": expected["task"], "seed": expected["seed"], "response_sequence_sha256": digest(responses),
                 "transport": "in_memory_recorded_responses", "model": MEMORY_MODEL, "retries": 0,
                 "offline_budget_s": expected["offline_budget_s"], "source_online_budget_s": source["execution"]["online_budget_s"],
                 "max_episode_steps": expected["max_episode_steps"], "max_turns": None, "max_tokens": 8192}
        bound.update({k: source["execution"][k] for k in ("tool_choice", "nudges", "feedback", "images")})
        need(source["execution"]["max_episode_steps"] == expected["max_episode_steps"], "source horizon differs")
        if bootstrap:
            bound["bundle_sha256"] = expected["source_bundle_sha256"]
            need(result["online_source_budget_s"] == source["execution"]["online_budget_s"], "bootstrap source budget differs")
        else:
            bound.update({k: result[k] for k in ("candidate_sha256", "source_bundle_sha256", "parent_policy_sha256",
                                                "parent_representation", "lineage_sha256", "implementation_sha256")})
            bound["requires_external_process_watchdog"] = True
        need(all(k in protocol and protocol[k] == v for k, v in bound.items()), "execution protocol differs from frozen source/plan")
        initial, ordered_images = _initial(reader, result, expected)
        initial_snapshot = reader.read("initial.json")
        need(all(initial_snapshot[k] == result[k] for k in INITIAL + ("task", "seed", "protocol", "response_sequence_sha256")),
             "pre-execution initial snapshot differs")
        native = _native(reader, result, responses, protocol, ordered_images)
        steps = native["env_steps"]
        need(steps <= expected["max_episode_steps"], "environment horizon exceeded")
        if expected["task"] == "ActiveTrack" and result["environment_success"]:
            need(steps == 500, "ActiveTrack survival requires 500 steps")
        number(result["wall_s"], "episode wall time")
        if bootstrap:
            need(result["environment_success"] is eligible["success"] and result["status"] == eligible["status"]
                 and result["env_steps"] == eligible["env_steps"], "bootstrap verdict differs from frozen eligible audit")
        access = bool(static_flags or native["runtime_access_flags"])
        row.update(valid=True, status=result["status"], environment_success=result["environment_success"],
                   env_steps=steps, wall_s=result["wall_s"], initial=initial, finish_status=(result["finish"] or {}).get("status"),
                   evaluation_model_calls=0, evaluation_tokens=0, network_requests=0,
                   recorded_dispatches=native["recorded_dispatches"], policy_exception=native["policy_exception"],
                   policy_exceptions=native["policy_exceptions"], static_access_flags=static_flags,
                   runtime_access_flags=native["runtime_access_flags"], policy_violation=access, access_violation=access)
        if expected["task"] == "ActiveTrack":
            row["tracking_quality"] = tracking_quality(native["ledger"], steps)
    except (OSError, ValueError, KeyError, TypeError, IndexError, SyntaxError, RecursionError) as exc:
        row["errors"].append(str(exc))
        row.update(valid=False, environment_success=None, env_steps=None, wall_s=None, finish_status=None,
                   evaluation_model_calls=None, evaluation_tokens=None, network_requests=None)
        if row["status"] != "outer_timeout":
            row["status"] = "incomplete_or_invalid"
    return _finish(row, reader)
