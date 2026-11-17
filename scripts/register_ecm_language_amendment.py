"""Seal the one ECM language-cache amendment after non-model parity validation."""
from __future__ import annotations

import argparse
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.agent_evaluation.transport import encode
from repro.agent_evaluation_campaign import amendments as a
from repro.agent_evaluation_campaign.protocol import sources
from repro.agent_evaluation_campaign.runner import history


def archive(files):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as writer:
        for name, raw in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mtime, info.mode = len(raw), 0, 0o644
            writer.addfile(info, io.BytesIO(raw))
    return gzip.compress(buffer.getvalue(), mtime=0)


def register(protocol, run, validation, parent_revision):
    protocol, run, validation = map(Path, (protocol, run, validation))
    plan = json.loads(protocol.read_bytes())
    a.require(plan["sha256"] == a.PARENT, "wrong parent protocol")
    a.require(a.sha(protocol.read_bytes()) == "4aa99a0bd9352be77de7ee5d141d2a5fffc2ed942aca342789b2b94ee0c03ff1", "parent bytes")
    segments, rows = history(run, plan["batches"][50], plan)
    a.require(len(rows) == 6 and rows[-1]["index"] == a.START-1
        and segments[-1]["summary"]["stop_reason"] == "infrastructure"
        and segments[-1]["summary"]["unattempted_indices"][0] == a.START, "continuation boundary")
    current = sources()
    a.require(current["agent_runtime"] == plan["sources"]["agent_runtime"], "agent mechanism or native interface changed")
    parent = plan["sources"]["campaign_and_panels"]
    now = current["campaign_and_panels"]
    a.require({n for n in set(parent) | set(now) if parent.get(n) != now.get(n)} == a.CHANGES, "source scope")
    files, changes = {}, {}
    for name in sorted(a.CHANGES):
        old = None
        if name in parent:
            old = subprocess.check_output(["git", "show", parent_revision + ":" + name], cwd=ROOT)
            a.require(a.sha(old) == parent[name], "original source differs: " + name)
            files["before/" + name] = old
        new = (ROOT / name).read_bytes()
        files["after/" + name] = new
        changes[name] = {"before": a.sha(old) if old is not None else None, "after": a.sha(new)}
    language = "repro/agent_evaluation_panels/language.py"
    old = files["before/" + language]
    expected = old.replace(b"    for envelope in backend._envelopes:\n",
        b"    # PSM retains emitted envelopes; ECM constructs them from live state.\n"
        b"    envelopes = getattr(backend, \"_envelopes\", ())\n    for envelope in envelopes:\n", 1)
    expected = expected.replace(b"    for envelope in backend._envelopes:\n", b"    for envelope in envelopes:\n", 1)
    a.require(expected == files["after/" + language], "language change exceeds cache compatibility fix")
    support = {name: a.sha((ROOT / name).read_bytes()) for name in sorted(a.SUPPORT)}
    files.update({"after/" + name: (ROOT / name).read_bytes() for name in support})
    summary_raw = (validation / "summary.json").read_bytes()
    summary = json.loads(summary_raw)
    a.require(summary["checks"] == 40 and summary["all_checks_passed"] and summary["model_requests"] == 0
        and summary["fixed_source_sha256"] == changes[language]["after"], "validation does not cover this fix")
    artifacts = {a.NAME + "-sources.tar.gz": archive(files), a.NAME + "-validation.json": summary_raw,
        a.NAME + "-validation-evidence.tar.gz": archive({"validation/" + p.relative_to(validation).as_posix(): p.read_bytes()
            for p in sorted(validation.rglob("*")) if p.is_file()})}
    manifest = {"schema": "surrol-source-amendment-v1", "name": a.NAME,
        "parent_protocol_sha256": plan["sha256"], "parent_revision": parent_revision,
        "effective_start_index": a.START, "changes": changes, "support_sources": support,
        "artifacts": {name: a.sha(raw) for name, raw in artifacts.items()},
        "retained_failed_attempt": {"index": rows[-1]["index"], "case_id": rows[-1]["case_id"],
            "result_sha256": rows[-1]["result_sha256"], "process": rows[-1]["process"]},
        "scientific_scope": "Only B1 instruction cache compatibility changes; original protocol, cases, schedule, budgets, agent mechanisms and failed attempt remain unchanged. Source validation and per-case receipts record the amendment. No replacement attempt."}
    manifest["sha256"] = a.sha(encode(manifest))
    destination = protocol.parent / a.RELATIVE.parent
    destination.mkdir(parents=True, exist_ok=False)
    for name, raw in artifacts.items():
        (destination / name).write_bytes(raw)
    (protocol.parent / a.RELATIVE).write_bytes(encode(manifest))
    a.load(protocol.parent, plan, actual_sources=current, required=True)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--parent-revision", required=True)
    args = parser.parse_args()
    manifest = register(args.protocol, args.run, args.validation, args.parent_revision)
    print(json.dumps({"amendment": manifest["name"], "sha256": manifest["sha256"], "effective_start_index": a.START}))
