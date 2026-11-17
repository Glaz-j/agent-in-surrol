"""Bounded serial dispatch with immutable attempts and explicit continuations."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from repro.agent_evaluation.study import receipt_accounting
from repro.agent_evaluation.transport import write_new
from repro.paired.process_watchdog import run_process
from .protocol import validate, ROOT
from .amendments import START, RELATIVE, load as load_amendment, mirror, receipt, verify_case


def read(path):
    return json.loads(Path(path).read_bytes())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def history(root, batch, plan):
    folder = root / batch["id"]
    segments, rows, amendment = [], [], None
    for index, directory in enumerate(sorted(folder.glob("dispatch_*"))):
        if directory.name != f"dispatch_{index:03d}":
            raise ValueError("dispatch history is not contiguous")
        summary_path = directory / "summary.json"
        if not summary_path.exists():
            raise ValueError("unfinished dispatcher receipt; inspect its owned process before recovery")
        summary = read(summary_path)
        expected_parent = segments[-1]["digest"] if segments else None
        if (summary["protocol_sha256"] != plan["sha256"] or summary["parent_summary_sha256"] != expected_parent
                or summary["batch_id"] != batch["id"]):
            raise ValueError("dispatch provenance differs")
        for row in summary["rows"]:
            expected_index = batch["indices"][len(rows)]
            case = plan["cases"][expected_index]
            case_dir = folder / case["id"]
            if row["index"] != expected_index or read(case_dir / "claim.json") != case:
                raise ValueError("attempt ordering changed or case repeated")
            if read(case_dir / "process.json") != row["process"]:
                raise ValueError("process receipt changed")
            if expected_index >= START and amendment is None:
                amendment = load_amendment(root, plan, required=True)
            verify_case(case_dir, plan, expected_index, amendment, process=row["process"])
            result_path = case_dir / "episode/result.json"
            actual = digest(result_path) if result_path.exists() else None
            if actual != row["result_sha256"] or receipt_accounting(case_dir / "episode") != row["accounting"]:
                raise ValueError("previous attempt or accounting changed")
            rows.append(row)
        segments.append({"summary": summary, "digest": digest(summary_path)})
    if len(rows) > len(batch["indices"]):
        raise ValueError("too many formal attempts")
    return segments, rows


def preflight(protocol, plan):
    names = {protocol.relative_to(ROOT).as_posix(),
             *plan["sources"]["campaign_and_panels"],
             *plan["sources"]["agent_runtime"]["evaluation_sources"]}
    amendment = load_amendment(protocol.parent, plan)
    if amendment is not None:
        names.update(amendment["changes"])
        names.update(amendment["support_sources"])
        names.add((protocol.parent / RELATIVE).relative_to(ROOT).as_posix())
        names.update((protocol.parent / RELATIVE.parent / n).relative_to(ROOT).as_posix()
                     for n in amendment["artifacts"])
    for name in sorted(names):
        if subprocess.check_output(["git", "show", "HEAD:" + name], cwd=ROOT) != (ROOT / name).read_bytes():
            raise ValueError("commit exact formal implementation and protocol before dispatch")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT) != subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT):
        raise ValueError("push formal protocol before dispatch")


def run(protocol, root, batch_index, *, acknowledge_infrastructure_stop=False):
    if sys.platform != "linux":
        raise ValueError("formal dispatch uses the pinned WSL/Linux process-group watchdog")
    import fcntl
    protocol, root = Path(protocol).absolute(), Path(root).absolute()
    plan = validate(protocol)
    if not 0 <= batch_index < len(plan["batches"]):
        raise ValueError("unregistered batch")
    preflight(protocol, plan)
    root.mkdir(parents=True, exist_ok=True)
    with (root / "dispatcher.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (root / "protocol.json").exists():
            if read(root / "protocol.json") != plan:
                raise ValueError("campaign output belongs to another protocol")
        else:
            write_new(root / "protocol.json", plan)
        amendment = mirror(protocol, root, plan)
        all_rows, last_summary = [], None
        batch = plan["batches"][batch_index]
        for i, previous in enumerate(plan["batches"][:batch_index + 1]):
            segments, previous_rows = history(root, previous, plan)
            if i < batch_index and len(previous_rows) != len(previous["indices"]):
                raise ValueError("finish the preceding batch without replacing attempted cases")
            if segments:
                last_summary = segments[-1]["summary"]
            all_rows.extend(previous_rows)
        if last_summary and last_summary["stop_reason"] == "infrastructure" and not acknowledge_infrastructure_stop:
            raise ValueError("review infrastructure stop and explicitly acknowledge before continuing")
        segments, previous_rows = history(root, batch, plan)
        if len(previous_rows) == len(batch["indices"]):
            raise ValueError("batch already attempted in full; no automatic reruns")
        if len(segments) >= batch["max_dispatches"]:
            raise ValueError("registered dispatch count exhausted")
        cumulative_tokens = sum(r["accounting"]["known_total_tokens"] for r in all_rows)
        cumulative_requests = sum(r["accounting"]["client_attempts"] for r in all_rows)
        batch_tokens = sum(r["accounting"]["known_total_tokens"] for r in previous_rows)
        if cumulative_tokens >= plan["reported_campaign_tokens_stop_after_episode"] or cumulative_requests >= plan["max_formal_client_requests"] or batch_tokens >= batch["max_total_reported_tokens"]:
            raise ValueError("registered cumulative resource threshold reached")
        batch_dir = root / batch["id"]
        dispatch = batch_dir / f"dispatch_{len(segments):03d}"
        dispatch.mkdir(parents=True, exist_ok=False)
        write_new(dispatch / "claim.json", {"pid": os.getpid(), "protocol_sha256": plan["sha256"],
                  "batch_id": batch["id"], "previous_attempts": len(previous_rows),
                  "acknowledged_infrastructure_stop": acknowledge_infrastructure_stop})
        started = time.monotonic()
        rows, dispatch_tokens, stop_reason = [], 0, "complete"
        for index in batch["indices"][len(previous_rows):]:
            if time.monotonic() - started + batch["outer_episode_deadline_s"] > batch["max_wall_s"]:
                stop_reason = "wall_budget"
                break
            case = plan["cases"][index]
            folder = batch_dir / case["id"]
            folder.mkdir(exist_ok=False)
            write_new(folder / "claim.json", case)
            source_receipt = receipt(plan, index, amendment)
            if source_receipt is not None:
                write_new(folder / "source-amendment.json", source_receipt)
            started_utc = datetime.now(timezone.utc).isoformat()
            try:
                process = run_process([sys.executable, "-u", "-m", "repro.agent_evaluation_campaign.worker",
                    "--protocol", str(protocol), "--index", str(index), "--out", str(folder / "episode")],
                    ROOT, folder / "process.log", batch["outer_episode_deadline_s"])
            except BaseException as exc:
                process = {"exit_code": None, "timed_out": False, "dispatcher_error_type": type(exc).__name__}
            process.update(started_utc=started_utc, ended_utc=datetime.now(timezone.utc).isoformat())
            if source_receipt is not None:
                process["source_amendment_sha256"] = amendment["sha256"]
            write_new(folder / "process.json", process)
            result_path = folder / "episode/result.json"
            result = read(result_path) if result_path.exists() else None
            accounting = receipt_accounting(folder / "episode")
            row = {"index": index, "case_id": case["id"], "process": process, "accounting": accounting,
                   "result_sha256": digest(result_path) if result_path.exists() else None,
                   "status": (result or {}).get("status"), "success": (result or {}).get("success")}
            rows.append(row)
            dispatch_tokens += accounting["known_total_tokens"]
            batch_tokens += accounting["known_total_tokens"]
            cumulative_tokens += accounting["known_total_tokens"]
            cumulative_requests += accounting["client_attempts"]
            print(json.dumps({"case": case["id"], "status": row["status"], "success": row["success"],
                              "campaign_known_tokens": cumulative_tokens, "campaign_requests": cumulative_requests}), flush=True)
            if (process["exit_code"] != 0 or process["timed_out"] or result is None or accounting["unknown_usage_attempts"]
                    or result.get("provider_failed") or result.get("host_error_type")):
                stop_reason = "infrastructure"
                break
            if (dispatch_tokens >= batch["reported_tokens_stop_after_episode"] or batch_tokens >= batch["max_total_reported_tokens"]
                    or cumulative_tokens >= plan["reported_campaign_tokens_stop_after_episode"]
                    or cumulative_requests >= plan["max_formal_client_requests"]):
                stop_reason = "token_or_request_budget"
                break
        complete = len(previous_rows) + len(rows) == len(batch["indices"])
        # Preserve a last-case infrastructure stop even if all case IDs were attempted.
        if complete and stop_reason != "infrastructure":
            stop_reason = "complete"
        summary = {"schema": "surrol-agent-evaluation-dispatch-v1", "protocol_sha256": plan["sha256"],
                   "batch_id": batch["id"], "parent_summary_sha256": segments[-1]["digest"] if segments else None,
                   "rows": rows, "attempted_batch_total": len(previous_rows) + len(rows),
                   "batch_attempted_in_full": complete, "stop_reason": stop_reason,
                   "dispatch_known_tokens": dispatch_tokens, "batch_known_tokens": batch_tokens,
                   "campaign_known_tokens": cumulative_tokens, "campaign_client_requests": cumulative_requests,
                   "wall_s": time.monotonic() - started,
                   "unattempted_indices": batch["indices"][len(previous_rows) + len(rows):]}
        write_new(dispatch / "summary.json", summary)
        return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--batch-index", type=int, required=True)
    parser.add_argument("--acknowledge-infrastructure-stop", action="store_true")
    args = parser.parse_args()
    result = run(args.protocol, args.out, args.batch_index,
                 acknowledge_infrastructure_stop=args.acknowledge_infrastructure_stop)
    print(json.dumps({k: result[k] for k in ("batch_id", "batch_attempted_in_full", "stop_reason", "campaign_known_tokens")}))
