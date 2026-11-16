"""Audit completed native preflight receipts without model or environment calls."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    freeze = read(args.run / "freeze.json")
    summary = read(args.run / "summary.json")
    expected = [c for c in freeze["cases"] if c["split"] == "preflight"]
    assert summary["freeze_sha256"] == freeze["sha256"]
    assert [e["case"] for e in summary["episodes"]] == [c["id"] for c in expected]
    receipts = []
    for case, item in zip(expected, summary["episodes"]):
        parent = args.run / case["id"]
        folder = parent / "episode"
        result = read(folder / "result.json")
        assert sha(folder / "result.json") == item["result_sha256"]
        process = read(parent / "process.json")
        assert process["exit_code"] == 0 and not process["timed_out"]
        assert result["case"] == case and result["candidate"] == {"operating_policy": ""}
        assert result["status"] == "completed" and not result["infrastructure_failed"]
        assert result["prompt_sha256"] == result["native_prompt_sha256"] == sha(folder / "prompt.txt")
        assert (folder / "prompt.txt").read_bytes() == (folder / "native_prompt.txt").read_bytes()
        for relative, value in result["evidence_sha256"].items():
            path = (folder / relative).resolve()
            assert path.is_relative_to(folder.resolve()) and sha(path) == value
        accounting = result["accounting"]
        records = accounting["model_records"]
        assert not accounting["provider_failed"] and accounting["cached_responses_consumed"] == accounting["local_retries"] == 0
        assert accounting["model_calls"] == result["model_calls"] == len(records) <= 40
        for record in records:
            call = folder / "arbitration" / f"model_{record['attempt']:02d}"
            assert read(call / "record.json") == record and record["status"] == "valid_reply"
            assert sha(call / "request.body") == record["request_sha256"]
            assert sha(call / "response.body") == record["response_sha256"]
            body = read(call / "request.body")
            assert body["model"] == "gpt-6-astra" and body["reasoning_effort"] == "high" and body["max_tokens"] == 8192
            usage = read(call / "response.body")["usage"]
            assert usage["prompt_tokens"] == record["tokens"]["input_tokens"]
            assert usage["completion_tokens"] == record["tokens"]["output_tokens"]
            assert usage["total_tokens"] == record["tokens"]["total_tokens"]
        states = read(folder / "final_state.json")
        assert result["success"] == bool(any(s["success"] for s in states)) == item["success"]
        receipts.append({"case": case["id"], "result_sha256": sha(folder / "result.json"),
                         "success": result["success"], "model_calls": len(records),
                         "tokens": {key: sum(r["tokens"][key] for r in records) for key in
                                    ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")},
                         "sealed_files": len(result["evidence_sha256"]), "exact_native_prompt": True})
    audit = {"schema": "online-gepa-preflight-audit-v1", "complete": True,
             "research_comparison": False, "freeze_sha256": freeze["sha256"],
             "auditor_sha256": sha(Path(__file__)), "episodes": receipts,
             "all_attempt_calls": sum(r["model_calls"] for r in receipts),
             "all_attempt_known_tokens": sum(r["tokens"]["total_tokens"] for r in receipts)}
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(audit, stream, indent=2)
        stream.write("\n")
    print(json.dumps({k: audit[k] for k in ("complete", "research_comparison", "all_attempt_calls", "all_attempt_known_tokens")}))


if __name__ == "__main__":
    main()
