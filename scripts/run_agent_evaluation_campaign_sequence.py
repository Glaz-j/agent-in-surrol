"""Run a frozen batch sequence, auditing each terminal batch before proceeding."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.agent_evaluation_campaign.protocol import validate
from repro.agent_evaluation_campaign.runner import run
from repro.agent_evaluation.transport import write_new
from scripts.audit_agent_evaluation_campaign import audit_batch


def run_sequence(protocol, root, start, stop=None):
    protocol, root = Path(protocol).absolute(), Path(root).absolute()
    plan = validate(protocol)
    stop = len(plan["batches"]) if stop is None else stop
    if not 0 <= start < stop <= len(plan["batches"]):
        raise ValueError("sequence outside the registered batch list")
    finished = []
    for index in range(start, stop):
        # No infrastructure acknowledgements or repeated attempts are supplied here.
        result = run(protocol, root, index)
        if not result["batch_attempted_in_full"] or result["stop_reason"] != "complete":
            return {"status": "stopped_for_review", "batch_index": index,
                    "reason": result["stop_reason"], "audited_batch_indices": finished}
        report = audit_batch(protocol, root, index)
        if not report["attempted_in_full"]:
            raise ValueError("terminal batch has incomplete independent evidence")
        destination = root / "audits" / (report["batch_id"] + ".json")
        destination.parent.mkdir(exist_ok=True)
        write_new(destination, report)
        finished.append(index)
        print(json.dumps({"event": "batch_audit_complete", "batch_index": index,
                          "batch_id": report["batch_id"], "attempted": report["attempted"],
                          "successes": report["native_successes"], "requests": report["requests"]}), flush=True)
    return {"status": "requested_batch_sequence_audited", "start": start, "stop_exclusive": stop,
            "audited_batch_indices": finished, "paper_complete": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start-batch", type=int, required=True)
    parser.add_argument("--stop-before-batch", type=int)
    args = parser.parse_args()
    result = run_sequence(args.protocol, args.out, args.start_batch, args.stop_before_batch)
    print(json.dumps(result), flush=True)
    raise SystemExit(0 if result["status"] == "requested_batch_sequence_audited" else 2)
