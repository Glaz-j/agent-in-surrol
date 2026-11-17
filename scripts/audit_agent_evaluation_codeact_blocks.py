"""Inspect received CodeAct blocks against archived transcripts and executed cells.

This is a descriptive service-boundary audit, not a causal failure classifier.
It never deduplicates code, invokes a model, or changes an experimental trial.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.aggregate_agent_evaluation_campaign import aggregate


def inspect_blocks(contents, assistant_contents, cells, response_indices=None):
    blocks, duplicates, multiple, malformed = [], [], [], []
    indices = list(range(1, len(contents)+1)) if response_indices is None else response_indices
    if len(indices) != len(contents):
        raise ValueError("response index count differs")
    for index, content in zip(indices, contents):
        if not isinstance(content, str):
            raise ValueError("non-text response requires separate protocol review")
        found = re.findall(r"<execute>(.*?)</execute>", content, flags=re.DOTALL)
        if content.count("<execute>") != len(found) or content.count("</execute>") != len(found):
            malformed.append(index)
            continue  # The frozen adapter does not execute malformed responses.
        if len(found) > 1:
            multiple.append(index)
        if len(found) != len(set(found)):
            duplicates.append(index)
        blocks.extend(found)
    return {
        "raw_responses_equal_assistant_transcript": contents == assistant_contents,
        "received_blocks_equal_executed_cells_in_order": blocks == cells,
        "complete_received_blocks": len(blocks), "executed_cells": len(cells),
        "responses_with_multiple_blocks": multiple,
        "responses_with_byte_identical_blocks": duplicates,
        "malformed_response_indices": malformed,
    }


def inspect_episode(read, sealed):
    """Compare observed completed text; preserve incomplete/nontext receipts."""
    contents, indices, excluded = [], [], []
    claims = sorted(n for n in sealed if re.fullmatch(r"requests/request_\d+/claim.json", n))
    unsupported_text = False
    for claim_name in claims:
        prefix = claim_name.rsplit("/", 1)[0]
        claim = json.loads(read(claim_name, sealed[claim_name]))
        index = claim["index"]
        record_name, body_name = prefix + "/record.json", prefix + "/response.body"
        record = json.loads(read(record_name, sealed[record_name])) if record_name in sealed else None
        status = record.get("status") if record else None
        body = None
        if body_name in sealed:
            try:
                body = json.loads(read(body_name, sealed[body_name]))
            except (ValueError, UnicodeError):
                pass
        choices = body.get("choices") if isinstance(body, dict) else None
        message = choices[0].get("message") if isinstance(choices, list) and choices and isinstance(choices[0], dict) else None
        text = message.get("content") if isinstance(message, dict) else None
        if status == "completed" and isinstance(text, str):
            contents.append(text); indices.append(index)
        else:
            unsupported_text |= status == "completed"
            excluded.append({"request_index": index, "record_status": status,
                "response_body_present": body_name in sealed,
                "response_contains_text": isinstance(text, str),
                "reason": "completed_response_without_text" if status == "completed" else "noncompleted_or_missing_receipt"})
    transcript_name = "runtime/messages.json"
    transcript_available = transcript_name in sealed
    messages = json.loads(read(transcript_name, sealed[transcript_name])) if transcript_available else []
    assistant = [m.get("content") for m in messages if m.get("role") == "assistant"]
    cell_names = sorted(n for n in sealed if re.fullmatch(r"workspace/cell_\d+.py", n))
    cells = [read(n, sealed[n]).decode("utf-8") for n in cell_names]
    result = inspect_blocks(contents, assistant, cells, indices)
    result.update(mapping_available=transcript_available and not unsupported_text,
        transcript_available=transcript_available, submitted_request_receipts=len(claims),
        completed_text_request_indices=indices, nonassistant_or_missing_response_records=excluded,
        complete_response_coverage=transcript_available and not excluded)
    if not result["mapping_available"]:
        result["raw_responses_equal_assistant_transcript"] = None
        result["received_blocks_equal_executed_cells_in_order"] = None
    return result


def inventory(protocol, releases):
    report = aggregate(protocol, releases)
    releases = Path(releases)
    rows = []
    for provenance in report["batches"]:
        batch = provenance["batch_id"]
        folder = releases / "batches" / batch
        audit = json.loads((folder / "audit.json").read_bytes())
        with tarfile.open(folder / "evidence.tar.gz", "r:gz") as archive:
            for row in audit["rows"]:
                if row["case"]["method"] != "codeact":
                    continue
                prefix = batch + "/" + row["case"]["id"] + "/episode/"
                inspected = {}

                def read(name, expected):
                    members = [m for m in archive.getmembers() if m.name == prefix + name]
                    if len(members) != 1 or not members[0].isfile():
                        raise ValueError("missing or duplicate evidence member: " + name)
                    raw = archive.extractfile(members[0]).read()
                    actual = hashlib.sha256(raw).hexdigest()
                    if actual != expected:
                        raise ValueError("evidence hash mismatch: " + name)
                    inspected[name] = actual
                    return raw

                result = json.loads(read("result.json", row["result_sha256"]))
                if result["case"] != row["case"] or (row["native_success"] is not None
                        and result["success"] is not row["native_success"]):
                    raise ValueError("result identity or verdict mismatch")
                sealed = result["evidence_sha256"]
                rows.append({"case": row["case"], "native_success": row["native_success"],
                    **inspect_episode(read, sealed),
                    "source": {"archive": "batches/" + batch + "/evidence.tar.gz",
                               "archive_sha256": provenance["archive_sha256"],
                               "member_prefix": prefix, "inspected_member_sha256": inspected}})
    return {
        "schema": "surrol-codeact-service-block-audit-v2",
        "protocol_sha256": report["protocol_sha256"],
        "protocol_file_sha256": hashlib.sha256(Path(protocol).read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "audited_campaign_episodes": len(report["rows"]),
        "codeact_episodes": len(rows),
        "episodes_with_identical_blocks_within_response": sum(bool(r["responses_with_byte_identical_blocks"]) for r in rows),
        "episodes_with_multiple_blocks": sum(bool(r["responses_with_multiple_blocks"]) for r in rows),
        "episodes_with_mapping_available": sum(r["mapping_available"] for r in rows),
        "episodes_with_mapping_unavailable": sum(not r["mapping_available"] for r in rows),
        "episodes_with_incomplete_response_coverage": sum(not r["complete_response_coverage"] for r in rows),
        "episodes_with_mapping_mismatch": sum(r["raw_responses_equal_assistant_transcript"] is False or
            r["received_blocks_equal_executed_cells_in_order"] is False for r in rows),
        "interpretation": "Mapping compares completed text responses with transcript and executed cells. Failed/missing/nontext receipts and unavailable transcripts remain separately visible. Exact duplicate code is not automatically erroneous or causal. The audit cannot distinguish model output from upstream proxy transformations. A mapping mismatch requires manual review, including timeout and protocol handling.",
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--releases", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = inventory(args.protocol, args.releases)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as handle:
        handle.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({k: v for k, v in result.items() if k not in ("rows", "interpretation")}))
