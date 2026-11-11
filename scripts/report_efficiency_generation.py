"""Audit frozen requests/raw responses and count every generation's reported cost."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode())


def need(condition, message):
    if not condition:
        raise ValueError(message)


def audit(root):
    root = Path(root)
    manifest = read(root / "manifest.json")
    need(manifest["sha256"] == digest({k:v for k,v in manifest.items() if k != "sha256"}), "manifest hash")
    rows, errors, pending = [], [], []
    for slot in manifest["slots"]:
        folder = root / "attempts" / slot["id"]
        request_folder = root / "requests" / slot["id"]
        if not (folder / "process.json").exists():
            pending.append(slot["id"])
            continue
        process = read(folder / "process.json")
        generation = folder / "generation"
        row = {"id": slot["id"], "task": slot["task"], "method": slot["method"], "replicate": slot["replicate"],
               "tokens": None, "valid": False, "usable_candidate": False, "status": "incomplete"}
        try:
            request_raw = (request_folder / "request.body").read_bytes()
            need(sha(request_raw) == slot["request_sha256"], "request checksum")
            need((generation / "request.body.json").read_bytes() == request_raw, "sent request changed")
            request = json.loads(request_raw)
            need(request["model"] == "gpt-6-astra" and request["reasoning_effort"] == "high" and request["max_tokens"] == 8192, "request contract")
            need(digest(read(request_folder / "context.json")) == slot["context_sha256"], "context checksum")
            record = read(generation / "result.json")
            row["status"] = record["status"]
            row["http_attempts"] = record["http_attempts"]
            row["wall_s"] = record["wall_s"]
            need(record["http_attempts"] == 1 and record["automatic_retries"] == 0, "request count")
            need(record["request_sha256"] == slot["request_sha256"] and record["context_sha256"] == slot["context_sha256"], "record request identity")
            need(not process["timed_out"], "watchdog timeout; usage may be unknown")
            raw = (generation / "response.body").read_bytes()
            need(sha(raw) == record["response_sha256"] and len(raw) == record["response_bytes"], "response checksum")
            need(record["response_body_complete"] and record["response_body_archived"], "incomplete provider body")
            payload = json.loads(raw)
            if record["status"] == "http_error":
                need(process["exit_code"] == 2 and 400 <= record["http_status"] < 600, "HTTP failure process/status")
                need(not (generation / "candidate.json").exists(), "HTTP failure produced candidate")
                need(record["tokens"] is None and record["provider_usage"] is None, "HTTP failure unknown usage")
                need(isinstance(payload.get("error"), dict), "HTTP error body")
                row.update(valid=True, http_status=record["http_status"],
                           infrastructure_failure=True, usage_unknown=True,
                           error_code=payload["error"].get("code"),
                           evidence_sha256={"request": sha(request_raw), "response": sha(raw),
                                            "result": sha((generation / "result.json").read_bytes())})
                rows.append(row)
                continue
            need(payload.get("model") == "gpt-6-astra" and record["response_model"] == payload["model"], "response model")
            usage = payload["usage"]
            expected = {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"],
                        "total_tokens": usage["total_tokens"],
                        "cached_input_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
                        "reasoning_output_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")}
            need(all(type(expected[k]) is int and expected[k] >= 0 for k in ("input_tokens", "output_tokens", "total_tokens")), "required usage counters")
            need(expected["input_tokens"] + expected["output_tokens"] == expected["total_tokens"], "usage total")
            for detail, maximum in (("cached_input_tokens", "input_tokens"), ("reasoning_output_tokens", "output_tokens")):
                value = expected[detail]
                need(value is None or type(value) is int and 0 <= value <= expected[maximum], "optional usage counter")
            need(record["tokens"] == expected and record["provider_usage"] == usage, "normalized usage")
            row["tokens"] = expected
            if record["status"] == "valid_candidate":
                need(process["exit_code"] == 0 and record["http_status"] == 200, "candidate process/status")
                candidate = read(generation / "candidate.json")
                need(candidate["candidate_sha256"] == record["candidate_sha256"] == digest({k:v for k,v in candidate.items() if k != "candidate_sha256"}), "candidate checksum")
                calls = payload["choices"][0]["message"]["tool_calls"]
                need(len(calls) == 1 and calls[0]["function"]["name"] == "submit_candidate", "candidate submission")
                submission = json.loads(calls[0]["function"]["arguments"])
                need(submission["cells"] == candidate["cells"] and submission["finish"] == candidate["finish"], "candidate differs from provider")
                row.update(usable_candidate=True, candidate_sha256=candidate["candidate_sha256"])
            elif record["status"] == "invalid_candidate":
                need(process["exit_code"] == 2 and not (generation / "candidate.json").exists(), "invalid candidate evidence")
            else:
                raise ValueError("non-candidate response needs manual infrastructure classification")
            row["valid"] = True
            row["evidence_sha256"] = {"request": sha(request_raw), "response": sha(raw), "result": sha((generation / "result.json").read_bytes())}
        except Exception as exc:
            errors.append({"id": slot["id"], "error": str(exc)})
        rows.append(row)
    totals = {}
    for key in ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens"):
        values = [r["tokens"][key] for r in rows if r["tokens"] is not None and r["tokens"][key] is not None]
        totals[key] = {"reported_sum": sum(values), "known_attempts": len(values), "unknown_attempts": len(rows)-len(values)}
    return {"schema": "efficiency-generation-audit-v1", "manifest_sha256": manifest["sha256"],
            "complete_valid": not errors and not pending, "planned": len(manifest["slots"]),
            "terminal": len(rows), "pending": pending, "errors": errors,
            "http_failures": sum(bool(r.get("infrastructure_failure")) for r in rows),
            "usage_complete": not pending and all(r["tokens"] is not None for r in rows),
            "statuses": dict(Counter(r["status"] for r in rows)), "tokens": totals, "cost_usd": None,
            "attempts": rows, "note": "Reported routing identity only; invalid candidates retain their provider usage. Unknown usage is not zero."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    report = audit(args.root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
    print(json.dumps({k:report[k] for k in ("complete_valid", "terminal", "statuses", "errors", "tokens")}))
    return 0 if report["complete_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
