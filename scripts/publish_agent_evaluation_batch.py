"""Audit and package one formal batch without changing any run artifact."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_agent_evaluation_campaign import audit_batch, FIELDS
from repro.agent_evaluation.transport import encode, write_new
from repro.agent_evaluation import METHODS, EFFORTS


def package(protocol, run, batch_index, out):
    run, out = Path(run).absolute(), Path(out).absolute()
    report = audit_batch(protocol, run, batch_index)
    out.mkdir(parents=True, exist_ok=True)
    if any((out / name).exists() for name in ("audit.json", "evidence.tar.gz", "findings.md")):
        raise ValueError("choose a new publication destination; existing evidence is immutable")
    folder = run / report["batch_id"]
    files = [run / "protocol.json", *sorted(p for p in folder.rglob("*") if p.is_file())]
    files.extend(sorted(p for p in (run / "amendments").rglob("*") if p.is_file()))
    buffer, size = io.BytesIO(), 0
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for path in files:
            if path.is_symlink():
                raise ValueError("unexpected evidence symlink")
            raw = path.read_bytes()
            info = tarfile.TarInfo(path.relative_to(run).as_posix())
            info.size, info.mtime, info.mode = len(raw), 0, 0o644
            archive.addfile(info, io.BytesIO(raw))
            size += len(raw)
    packed = gzip.compress(buffer.getvalue(), mtime=0)
    (out / "evidence.tar.gz").write_bytes(packed)
    write_new(out / "audit.json", report)
    write_new(out / "archive.json", {"archive_sha256": hashlib.sha256(packed).hexdigest(),
              "audit_sha256": hashlib.sha256((out / "audit.json").read_bytes()).hexdigest(),
              "raw_bytes": size, "compressed_bytes": len(packed), "files": len(files),
              "publisher_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    rows = report["rows"]
    usage = {key: {"known_sum": sum(r["usage"][key]["known_sum"] for r in rows),
                   "unknown_records": sum(r["usage"][key]["unknown_records"] for r in rows)} for key in FIELDS}
    lines = [f"# {report['batch_id']}", "",
             f"Attempted **{report['attempted']}/{report['planned']}** planned episodes; confirmed native successes **{report['native_successes']}**; "
             f"unknown native verdicts **{report['unknown_native_verdicts']}**; infrastructure failures **{report['infrastructure_failures']}**.", "",
             "This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.", "",
             "| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for method in METHODS:
        for effort in EFFORTS:
            selected = [r for r in rows if r["case"]["method"] == method and r["case"]["effort"] == effort]
            if selected:
                lines.append(f"| {method} | {effort} | {len(selected)} | {sum(r['native_success'] is True for r in selected)} | "
                             f"{sum(r['requests'] for r in selected)} | {sum(r['usage']['total_tokens']['known_sum'] for r in selected):,} | "
                             f"{sum(r['usage']['total_tokens']['unknown_records'] for r in selected)} |")
    lines.extend(["", "## Accounting", ""])
    for field, value in usage.items():
        lines.append(f"- {field}: known subtotal {value['known_sum']:,}; unknown records {value['unknown_records']}.")
    lines.extend(["", "Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.", "",
                  "## Audit coverage", "",
                  "The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.", "",
                  "The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:", "", "```bash",
                  "python scripts/audit_agent_evaluation_campaign.py \\",
                  "  --protocol EXTRACTED/protocol.json --run EXTRACTED \\",
                  f"  --batch-index {batch_index} --out NEW_AUDIT.json", "```", ""])
    (out / "findings.md").write_bytes("\n".join(lines).encode())
    return {"batch_id": report["batch_id"], "attempted": report["attempted"], "successes": report["native_successes"],
            "requests": report["requests"], "known_total_tokens": usage["total_tokens"]["known_sum"],
            "archive_sha256": hashlib.sha256(packed).hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--batch-index", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(package(args.protocol, args.run, args.batch_index, args.out)))
