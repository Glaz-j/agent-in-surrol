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


def inspect_blocks(contents, assistant_contents, cells):
    blocks, duplicates, multiple, malformed = [], [], [], []
    for index, content in enumerate(contents, 1):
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
                if result["case"] != row["case"] or result["success"] is not row["native_success"]:
                    raise ValueError("result identity or verdict mismatch")
                sealed = result["evidence_sha256"]
                names = sorted(n for n in sealed if re.fullmatch(r"requests/request_\d+/response.body", n))
                contents = [json.loads(read(n, sealed[n]))["choices"][0]["message"]["content"] for n in names]
                messages = json.loads(read("runtime/messages.json", sealed["runtime/messages.json"]))
                assistant = [m["content"] for m in messages if m["role"] == "assistant"]
                cell_names = sorted(n for n in sealed if re.fullmatch(r"workspace/cell_\d+.py", n))
                cells = [read(n, sealed[n]).decode("utf-8") for n in cell_names]
                rows.append({"case": row["case"], "native_success": row["native_success"],
                    **inspect_blocks(contents, assistant, cells),
                    "source": {"archive": "batches/" + batch + "/evidence.tar.gz",
                               "archive_sha256": provenance["archive_sha256"],
                               "member_prefix": prefix, "inspected_member_sha256": inspected}})
    return {
        "schema": "surrol-codeact-service-block-audit-v1",
        "protocol_sha256": report["protocol_sha256"],
        "protocol_file_sha256": hashlib.sha256(Path(protocol).read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "audited_campaign_episodes": len(report["rows"]),
        "codeact_episodes": len(rows),
        "episodes_with_identical_blocks_within_response": sum(bool(r["responses_with_byte_identical_blocks"]) for r in rows),
        "episodes_with_multiple_blocks": sum(bool(r["responses_with_multiple_blocks"]) for r in rows),
        "episodes_with_mapping_mismatch": sum(not r["raw_responses_equal_assistant_transcript"] or
            not r["received_blocks_equal_executed_cells_in_order"] for r in rows),
        "interpretation": "Exact duplicate code is not automatically erroneous or causal. The audit cannot distinguish model output from upstream proxy transformations. A mapping mismatch requires manual review, including timeout and protocol handling.",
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
