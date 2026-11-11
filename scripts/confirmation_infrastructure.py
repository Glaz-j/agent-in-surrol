"""Strict, hash-bound classification of explicitly reviewed HTTP outage records."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKEN_FIELDS = ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def registry(path, root, manifest):
    if path is None:
        return {}, None
    path = Path(path).resolve()
    need(path.is_relative_to(ROOT), "disposition outside repository")
    doc = read(path)
    need(doc["schema"] == "confirmation-infrastructure-disposition-v1", "disposition schema")
    need(manifest["stage"] == "confirmation" and doc["freeze_sha256"] == manifest["freeze_sha256"], "disposition freeze")
    protocol = ROOT / doc["protocol_path"]
    need(sha(protocol) == doc["protocol_sha256"], "disposition protocol changed")
    cases = {c["id"]: c for c in manifest["cases"]}
    entries = {}
    for entry in doc["faults"]:
        name = entry["id"]
        need(name in cases and name not in entries and cases[name]["policy"] == "online", "disposition case")
        need(set(entry["files"]) == {"result.json", "process.json"}, "disposition evidence coverage")
        for filename, expected in entry["files"].items():
            need(sha(Path(root) / name / filename) == expected, "disposition evidence changed")
        entries[name] = entry
    need(bool(entries), "empty disposition")
    return entries, {"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path),
                     "protocol_path": doc["protocol_path"], "protocol_sha256": doc["protocol_sha256"]}


def validate_fault(entry, result, process):
    need(not process["timed_out"] and process["exit_code"] == 2, "provider fault process")
    need(result["status"] == "provider_error" and result["error"] is None and result["protocol_error"] is None,
         "provider fault cannot hide runtime/protocol error")
    records = result["accounting"]["model_records"]
    need(result["accounting"]["provider_failed"] and bool(records), "provider fault accounting")
    failed = [r for r in records if r["status"] == "provider_error"]
    need(len(failed) == 1 and records[-1] == failed[0], "provider fault must terminate request sequence")
    need(failed[0]["http_status"] == entry["http_status"] and 500 <= entry["http_status"] < 600,
         "reviewed HTTP service failure required")
    need(failed[0]["tokens"] is None, "unknown failed-request usage required")
    need(result["success"] == entry["observed_backend_success"] and result["env_steps"] == entry["observed_env_steps"],
         "reviewed endpoint changed")
    return {"http_status": entry["http_status"], "observed_backend_success": result["success"],
            "policy_endpoint_known": bool(result["success"]), "unknown_policy_endpoint": not result["success"]}


def usage_parts(records):
    return {field: {"reported_sum": sum(r["tokens"][field] for r in records
                                      if r["tokens"] is not None and r["tokens"][field] is not None),
                    "unknown_records": sum(r["tokens"] is None or r["tokens"][field] is None for r in records)}
            for field in TOKEN_FIELDS}
