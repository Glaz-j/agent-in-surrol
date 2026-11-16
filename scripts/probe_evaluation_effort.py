"""Twelve-request three-level probe for the SurRoL agent evaluation; generated code is never executed.

Freeze first. Run via scripts/run_with_local_proxy.py inside WSL. Replaying
public historical requests measures service behavior, not robot performance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.repair.generation import httpx_transport, _usage, _body_has_secret

PROFILE = Path("results/native-online-profile-v1-20261116/profile.json")
EPISODE = "BiPegTransfer_r0_s1000_clean_online"
DEPENDENCIES = ["scripts/probe_evaluation_effort.py", "scripts/run_with_local_proxy.py",
                "scripts/wsl_proxy_bridge.py", "repro/repair/generation.py"]
ORDERS = (("low", "medium", "high", "high", "medium", "low"),
          ("high", "medium", "low", "low", "medium", "high"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def write_new(path, value):
    with Path(path).open("xb") as stream:
        stream.write(encode(value))


def request_bytes(source, effort):
    body = json.loads(source)
    if body.get("model") != "gpt-6-astra" or body.get("reasoning_effort") != "high":
        raise ValueError("not the native high-effort Astra request")
    if effort not in ("low", "medium", "high"):
        raise ValueError("unregistered effort")
    body["reasoning_effort"] = effort
    return encode(body)


def freeze(path):
    profile = json.loads((ROOT / PROFILE).read_bytes())
    cases = []
    for attempt, order in enumerate(ORDERS, 1):
        call = next(c for c in profile["calls"] if c["episode"] == EPISODE and c["attempt"] == attempt)
        relative = f"runs/confirmation-main-v1-20261112/{EPISODE}/arbitration/model_{attempt:02d}/request.body"
        source = (ROOT / relative).read_bytes()
        if digest(source) != call["request_sha256"]:
            raise ValueError("historical request identity mismatch")
        for effort in order:
            cases.append({"index": len(cases) + 1, "source": relative,
                          "source_sha256": digest(source), "historical_phase": call["phase"],
                          "effort": effort, "request_sha256": digest(request_bytes(source, effort))})
    protocol = {"schema": "evaluation-effort-probe-v1", "model": "gpt-6-astra",
                "max_client_requests": 12, "per_request_process_timeout_s": 180,
                "http_operation_timeout_s": 150, "local_retries": 0,
                "proxy_internal_retries": "not disabled; upstream attempt count unknown",
                "requested_max_tokens": 8192, "upstream_output_cap_verified": False,
                "new_robot_episodes": 0, "generated_code_execution": False,
                "case_selection": "one already-exposed first request and the next observation-conditioned request; diagnostic only",
                "sequence": "first context LMHHML, second context HMLLMH; two repeats per effort/context",
                "cache_design": "no cache reset; actual reported cached inputs retained; no causal speed claim",
                "profile_sha256": digest((ROOT / PROFILE).read_bytes()),
                "dependencies": {p: digest((ROOT / p).read_bytes()) for p in DEPENDENCIES},
                "cases": cases}
    protocol["sha256"] = digest(encode(protocol))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_new(path, protocol)
    return protocol


def validate(path):
    protocol = json.loads(Path(path).read_bytes())
    body = {k: v for k, v in protocol.items() if k != "sha256"}
    if digest(encode(body)) != protocol["sha256"]:
        raise ValueError("protocol changed")
    if len(protocol["cases"]) != 12 or protocol["max_client_requests"] != 12:
        raise ValueError("invalid request budget")
    expected_efforts = list(ORDERS[0] + ORDERS[1])
    if ([c["index"] for c in protocol["cases"]] != list(range(1, 13))
            or [c["effort"] for c in protocol["cases"]] != expected_efforts):
        raise ValueError("unregistered request sequence")
    if set(protocol["dependencies"]) != set(DEPENDENCIES):
        raise ValueError("incomplete dependency freeze")
    for p, sha in protocol["dependencies"].items():
        if digest((ROOT / p).read_bytes()) != sha:
            raise ValueError("frozen implementation changed")
    if digest((ROOT / PROFILE).read_bytes()) != protocol["profile_sha256"]:
        raise ValueError("profile changed")
    for case in protocol["cases"]:
        source = (ROOT / case["source"]).read_bytes()
        if digest(source) != case["source_sha256"] or digest(request_bytes(source, case["effort"])) != case["request_sha256"]:
            raise ValueError("probe input changed")
    return protocol


def worker(protocol_path, index, folder):
    protocol = validate(protocol_path)
    if not 1 <= index <= len(protocol["cases"]):
        raise ValueError("worker index outside registered probe")
    case = protocol["cases"][index - 1]
    folder = Path(folder)
    raw = request_bytes((ROOT / case["source"]).read_bytes(), case["effort"])
    base = os.environ.get("OPENAI_BASE_URL", "")
    if base.rstrip("/") != "http://127.0.0.1:18317/v1":
        raise ValueError("probe requires the audited local bridge")
    key = os.environ["OPENAI_API_KEY"]
    if _body_has_secret(raw, key):
        raise ValueError("Credential in request")
    with (folder / "request.body").open("xb") as stream:
        stream.write(raw)
    result = {"index": index, "effort": case["effort"], "phase": case["historical_phase"],
              "request_sha256": digest(raw), "usage": None, "status": "attempted"}
    started = time.monotonic()
    try:
        status, _, response = httpx_transport(base, os.environ["OPENAI_API_KEY"])(raw, protocol["http_operation_timeout_s"])
        if _body_has_secret(response, key):
            raise ValueError("Credential in response")
        with (folder / "response.body").open("xb") as stream:
            stream.write(response)
        result.update(http_status=status, response_sha256=digest(response))
        payload = json.loads(response)
        if status != 200 or payload.get("model") != protocol["model"] or not payload.get("choices") or not isinstance(payload.get("usage"), dict):
            result["status"] = "provider_error"
        else:
            result["usage"] = _usage(payload)
            result["response_model"] = payload.get("model")
            result["finish_reasons"] = [c.get("finish_reason") for c in payload.get("choices", [])]
            result["tool_call_count"] = sum(len(c.get("message", {}).get("tool_calls") or []) for c in payload.get("choices", []))
            result["status"] = "completed"
    except Exception as exc:
        result.update(status="client_or_parse_error", error_type=type(exc).__name__)
    finally:
        result["wall_s"] = time.monotonic() - started
        write_new(folder / "record.json", result)


def run(protocol_path, out):
    protocol_path = Path(protocol_path).resolve()
    protocol = validate(protocol_path)
    relative = protocol_path.relative_to(ROOT).as_posix()
    if subprocess.check_output(["git", "show", "HEAD:" + relative], cwd=ROOT) != protocol_path.read_bytes():
        raise ValueError("Commit protocol before running")
    for path, sha in protocol["dependencies"].items():
        if digest(subprocess.check_output(["git", "show", "HEAD:" + path], cwd=ROOT)) != sha:
            raise ValueError("Commit exact dependency bytes before running")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT) != subprocess.check_output(["git", "rev-parse", "refs/remotes/origin/main"], cwd=ROOT):
        raise ValueError("Push protocol before running")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "protocol.json", protocol)
    attempts = []
    for case in protocol["cases"]:
        folder = out / f"request_{case['index']:02d}"
        folder.mkdir()
        write_new(folder / "claim.json", case)
        command = [sys.executable, str(Path(__file__).resolve()), "worker", "--protocol", str(protocol_path),
                   "--index", str(case["index"]), "--out", str(folder)]
        process = {"timeout": False}
        with (folder / "stdout.log").open("xb") as stdout, (folder / "stderr.log").open("xb") as stderr:
            try:
                completed = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                           timeout=protocol["per_request_process_timeout_s"], check=False)
                process["returncode"] = completed.returncode
            except subprocess.TimeoutExpired:
                process.update(timeout=True, returncode=None)
        write_new(folder / "process.json", process)
        record_path = folder / "record.json"
        record = json.loads(record_path.read_bytes()) if record_path.exists() else {
            "index": case["index"], "effort": case["effort"], "phase": case["historical_phase"],
            "status": "process_failed_usage_unknown", "usage": None}
        attempts.append(record)
        print(json.dumps(record), flush=True)
        if process["returncode"] != 0 or record["status"] != "completed":
            break
    summary = {"protocol_sha256": protocol["sha256"], "attempts": attempts,
               "new_robot_episodes": 0, "generated_code_executed": False,
               "status": "completed" if len(attempts) == 12 and all(a["status"] == "completed" for a in attempts) else "interrupted",
               "upstream_attempt_count": None, "upstream_hard_token_cap_verified": False,
               "reasoning_effort_honoring_proven": False, "robot_performance_claim": False}
    write_new(out / "summary.json", summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["freeze", "run", "worker"])
    parser.add_argument("--protocol")
    parser.add_argument("--out", required=True)
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    if args.mode == "freeze":
        print(json.dumps({"protocol_sha256": freeze(args.out)["sha256"]}))
    elif args.mode == "run":
        run(args.protocol, args.out)
    else:
        worker(args.protocol, args.index, args.out)


if __name__ == "__main__":
    main()
