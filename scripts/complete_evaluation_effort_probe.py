"""Continue only the unsent indices after the recorded local service outage.

Index 1 remains failed. No replacement request or extra robot episode is allowed.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import probe_evaluation_effort as probe

PARENT = "results/evaluation-effort-probe-v1-20261117/protocol.json"
INTERRUPTED = "runs/evaluation-effort-probe-v1-20261117"
PLAN = "results/evaluation-effort-probe-v1-20261117/continuation.json"
SOURCE = "scripts/complete_evaluation_effort_probe.py"


def prefix():
    run = ROOT / INTERRUPTED
    summary = json.loads((run / "summary.json").read_bytes())
    record = json.loads((run / "request_01/record.json").read_bytes())
    if (summary["status"] != "interrupted" or summary["attempts"] != [record]
            or record["index"] != 1 or record["error_type"] != "ConnectError"
            or record["status"] != "client_or_parse_error" or record["usage"] is not None
            or (run / "request_01/response.body").exists()):
        raise ValueError("not the recorded pre-recovery connection failure")
    if sorted(p.name for p in run.glob("request_*")) != ["request_01"]:
        raise ValueError("unexpected additional original attempts")
    return record, {p.relative_to(ROOT).as_posix(): probe.digest(p.read_bytes())
                    for p in sorted(run.rglob("*")) if p.is_file()}


def freeze():
    parent = probe.validate(ROOT / PARENT)
    first, seals = prefix()
    plan = {"schema": "evaluation-effort-probe-continuation-v1",
            "parent": PARENT, "parent_sha256": parent["sha256"],
            "interrupted_run": INTERRUPTED, "interrupted_files": seals,
            "retained_failure": first, "indices": list(range(2, 13)),
            "max_new_client_requests": 11, "max_combined_client_requests": 12,
            "retry_failed_index": False, "new_robot_episodes": 0,
            "reason": "Windows proxy and WSL bridge were stopped; restored existing services and missing WSLInterop registration; models endpoint then returned 200",
            "source_sha256": probe.digest((ROOT / SOURCE).read_bytes())}
    plan["sha256"] = probe.digest(probe.encode(plan))
    probe.write_new(ROOT / PLAN, plan)
    return plan


def validate():
    plan = json.loads((ROOT / PLAN).read_bytes())
    if probe.digest(probe.encode({k: v for k, v in plan.items() if k != "sha256"})) != plan["sha256"]:
        raise ValueError("continuation changed")
    if probe.validate(ROOT / PARENT)["sha256"] != plan["parent_sha256"]:
        raise ValueError("parent changed")
    if prefix() != (plan["retained_failure"], plan["interrupted_files"]):
        raise ValueError("original failure evidence changed")
    if (plan["indices"] != list(range(2, 13)) or plan["max_new_client_requests"] != 11
            or probe.digest((ROOT / SOURCE).read_bytes()) != plan["source_sha256"]):
        raise ValueError("continuation scope changed")
    return plan


def run(out):
    plan = validate()
    for name in (PLAN, SOURCE):
        if subprocess.check_output(["git", "show", "HEAD:" + name], cwd=ROOT) != (ROOT / name).read_bytes():
            raise ValueError("commit exact continuation first")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT) != subprocess.check_output(
            ["git", "rev-parse", "origin/main"], cwd=ROOT):
        raise ValueError("push continuation first")
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    probe.write_new(out / "continuation.json", plan)
    attempts = [plan["retained_failure"]]
    for index in plan["indices"]:
        folder = out / f"request_{index:02d}"
        folder.mkdir()
        process = {"timeout": False, "returncode": None}
        command = [sys.executable, str(ROOT / "scripts/probe_evaluation_effort.py"), "worker",
                   "--protocol", str(ROOT / PARENT), "--index", str(index), "--out", str(folder)]
        with (folder / "stdout.log").open("xb") as stdout, (folder / "stderr.log").open("xb") as stderr:
            try:
                process["returncode"] = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                                       timeout=180, check=False).returncode
            except subprocess.TimeoutExpired:
                process["timeout"] = True
        probe.write_new(folder / "process.json", process)
        record = json.loads((folder / "record.json").read_bytes()) if (folder / "record.json").exists() else {
            "index": index, "status": "process_failed_usage_unknown", "usage": None}
        attempts.append(record)
        print(json.dumps(record), flush=True)
        if record["status"] != "completed" or process != {"timeout": False, "returncode": 0}:
            break
    probe.write_new(out / "summary.json", {"continuation_sha256": plan["sha256"], "attempts": attempts,
                    "status": "attempts_exhausted" if len(attempts) == 12 else "interrupted",
                    "all_requests_successful": False, "failed_index_retried": False})


def audit(out):
    plan = validate()
    out = Path(out)
    summary = json.loads((out / "summary.json").read_bytes())
    if (summary["continuation_sha256"] != plan["sha256"] or summary["status"] != "attempts_exhausted"
            or len(summary["attempts"]) != 12 or summary["attempts"][0] != plan["retained_failure"]):
        raise ValueError("incomplete continuation")
    parent = probe.validate(ROOT / PARENT)
    for case, listed in zip(parent["cases"][1:], summary["attempts"][1:]):
        folder = out / f"request_{case['index']:02d}"
        record = json.loads((folder / "record.json").read_bytes())
        response_raw = (folder / "response.body").read_bytes()
        response = json.loads(response_raw)
        expected = probe.request_bytes((ROOT / case["source"]).read_bytes(), case["effort"])
        if ((folder / "request.body").read_bytes() != expected or record != listed
                or record["request_sha256"] != probe.digest(expected)
                or record["response_sha256"] != probe.digest(response_raw)
                or record["status"] != "completed" or record["http_status"] != 200
                or record["usage"] != probe._usage(response) or response["model"] != parent["model"]
                or record["response_model"] != response["model"]
                or [record[k] for k in ("index", "effort", "phase")] != [case["index"], case["effort"], case["historical_phase"]]
                or json.loads((folder / "process.json").read_bytes()) != {"timeout": False, "returncode": 0}):
            raise ValueError("receipt mismatch")
    return {"schema": "evaluation-effort-continuation-audit-v1", "client_attempts": 12,
            "completed_requests": 11, "service_failures": 1, "new_robot_episodes": 0,
            "upstream_effort_execution_proven": False, "upstream_attempts": None,
            "continuation_sha256": plan["sha256"], "rows": summary["attempts"],
            "source_files": {**plan["interrupted_files"], **{
                p.relative_to(ROOT).as_posix(): probe.digest(p.read_bytes())
                for p in sorted(out.rglob("*")) if p.is_file()}}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "run", "audit"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--audit-out", type=Path)
    args = parser.parse_args()
    if args.mode == "freeze":
        print(json.dumps({"sha256": freeze()["sha256"]}))
    elif args.mode == "run":
        run(args.out)
    else:
        result = audit(args.out)
        probe.write_new(args.audit_out, result)
        print(json.dumps({k: result[k] for k in ("client_attempts", "completed_requests", "service_failures")}))
