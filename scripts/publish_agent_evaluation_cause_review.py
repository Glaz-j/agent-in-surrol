"""Bind manually authored failure reviews to a complete, published batch.

This checks provenance and coverage, not the truth of a causal interpretation.
It never runs an agent, alters a trial, or fills in missing annotations.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import tarfile


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pointer_value(value, pointer):
    if pointer == "":
        return value
    if not pointer.startswith("/"):
        raise ValueError("invalid JSON pointer")
    for part in pointer[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            if not part.isdigit() or (len(part) > 1 and part.startswith("0")):
                raise ValueError("invalid array index")
            value = value[int(part)]
        else:
            value = value[part]
    return value


def sealed_bytes(archive, member, expected):
    matches = [m for m in archive.getmembers() if m.name == member]
    if len(matches) != 1 or not matches[0].isfile():
        raise ValueError("missing, duplicate or non-file evidence: " + member)
    raw = archive.extractfile(matches[0]).read()
    if digest(raw) != expected:
        raise ValueError("evidence hash mismatch: " + member)
    return raw


def check_locator(locator, raw):
    if not locator.get("supports"):
        raise ValueError("locator lacks a description")
    modes = sum(k in locator for k in ("json_pointer", "one_based_lines", "line_start"))
    if modes != 1:
        raise ValueError("locator must use exactly one addressing mode")
    if "json_pointer" in locator:
        pointer_value(json.loads(raw), locator["json_pointer"])
        return
    lines = raw.decode("utf-8").splitlines()
    if "one_based_lines" in locator:
        selected = locator["one_based_lines"]
    else:
        start, end = locator["line_start"], locator["line_end"]
        if end < start:
            raise ValueError("reversed line range")
        selected = list(range(start, end + 1))
    if not selected or any(type(n) is not int or not 1 <= n <= len(lines) for n in selected):
        raise ValueError("source line outside evidence")
    if locator["member"].endswith(".jsonl"):
        for n in selected:
            json.loads(lines[n - 1])


def validate_reviews(document, audit, archive):
    if not audit["attempted_in_full"] or audit["attempted"] != audit["planned"]:
        raise ValueError("batch is incomplete")
    if document["batch_id"] != audit["batch_id"]:
        raise ValueError("batch identity differs")
    rows = {r["case"]["id"]: r for r in audit["rows"]}
    expected = {case for case, row in rows.items() if row["native_success"] is not True}
    reviews = document["reviews"]
    identities = [r["case_id"] for r in reviews]
    if len(set(identities)) != len(identities) or set(identities) != expected:
        raise ValueError("review coverage differs from failed/unknown cases")
    for review in reviews:
        row = rows[review["case_id"]]
        if review["native_success"] is not row["native_success"]:
            raise ValueError("review native verdict differs")
        if review["result_sha256"] != row["result_sha256"]:
            raise ValueError("review result hash differs")
        if not review.get("cause_labels") or not review.get("observations") or not review.get("evidence_locators"):
            raise ValueError("review lacks labels, observations or evidence locators")
        prefix = audit["batch_id"] + "/" + review["case_id"] + "/episode/"
        result = json.loads(sealed_bytes(archive, prefix + "result.json", row["result_sha256"]))
        raw_sources = {}
        for name, source in review["sources"].items():
            if source["member"] != prefix + name:
                raise ValueError("source belongs to another case")
            expected_hash = row["result_sha256"] if name == "result.json" else result["evidence_sha256"].get(name)
            if not expected_hash or source["sha256"] != expected_hash:
                raise ValueError("source is not bound to sealed result")
            raw_sources[name] = sealed_bytes(archive, source["member"], expected_hash)
        for locator in review["evidence_locators"]:
            check_locator(locator, raw_sources[locator["member"]])
        if review.get("environment_steps") != row["env_steps"]:
            raise ValueError("environment step count differs")
        if "remaining_steps" in review:
            states = json.loads(raw_sources["final_state.json"])
            if not states or any(s["steps_left"] != review["remaining_steps"] for s in states):
                raise ValueError("remaining step count differs")
    control = document.get("negative_control_for_failure_indicator")
    if control:
        row = rows[control["case_id"]]
        if row["native_success"] is not True or control["result_sha256"] != row["result_sha256"]:
            raise ValueError("negative control is not a verified success")
        prefix = audit["batch_id"] + "/" + control["case_id"] + "/episode/"
        result = json.loads(sealed_bytes(archive, prefix + "result.json", row["result_sha256"]))
        expected_hash = result["evidence_sha256"]["public_trace.json"]
        if control["public_trace_sha256"] != expected_hash:
            raise ValueError("negative control trace differs")
        trace = json.loads(sealed_bytes(archive, prefix + "public_trace.json", expected_hash))
        for pointer in control["evidence_pointers"]:
            pointer_value(trace, pointer)
    return len(reviews)


def publish(batch, draft, out):
    batch, draft, out = Path(batch), Path(draft), Path(out)
    receipt = json.loads((batch / "archive.json").read_bytes())
    for filename, field in (("audit.json", "audit_sha256"), ("evidence.tar.gz", "archive_sha256")):
        if digest((batch / filename).read_bytes()) != receipt[field]:
            raise ValueError("published receipt mismatch: " + filename)
    audit = json.loads((batch / "audit.json").read_bytes())
    original = draft.read_bytes()
    document = json.loads(original)
    with tarfile.open(batch / "evidence.tar.gz", "r:gz") as archive:
        count = validate_reviews(document, audit, archive)
    output = copy.deepcopy(document)
    output.update(status="complete_batch_manual_review_with_verified_provenance",
                  reviewed_case_count=count, complete_failed_case_coverage=True,
                  archive_sha256=receipt["archive_sha256"], audit_sha256=receipt["audit_sha256"],
                  protocol_sha256=audit["protocol_sha256"], draft_sha256=digest(original),
                  validator_sha256=digest(Path(__file__).read_bytes()),
                  interpretation="Manual descriptive annotations; provenance validation does not establish counterfactual causation.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("xb") as handle:
        handle.write((json.dumps(output, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return {"batch_id": audit["batch_id"], "reviewed_cases": count, "sha256": digest(out.read_bytes())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", required=True, type=Path)
    parser.add_argument("--draft", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(publish(args.batch, args.draft, args.out)))
