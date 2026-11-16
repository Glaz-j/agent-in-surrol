"""Audit and package completed development evidence; does not push Git commits."""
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
from scripts.audit_agent_evaluation_development import audit
from repro.agent_evaluation import METHODS
from repro.agent_evaluation.transport import write_new


def archive_run(run, out):
    run, out = Path(run), Path(out)
    if (out / "evidence.tar.gz").exists():
        raise ValueError("evidence archive already exists")
    files = sorted(p for p in run.rglob("*") if p.is_file())
    buffer = io.BytesIO()
    raw_bytes = 0
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for path in files:
            if path.is_symlink():
                raise ValueError("unexpected evidence symlink")
            raw = path.read_bytes()
            raw_bytes += len(raw)
            info = tarfile.TarInfo(path.relative_to(run).as_posix())
            info.size, info.mtime, info.mode = len(raw), 0, 0o644
            archive.addfile(info, io.BytesIO(raw))
    packed = gzip.compress(buffer.getvalue(), mtime=0)
    (out / "evidence.tar.gz").write_bytes(packed)
    return {"archive_sha256": hashlib.sha256(packed).hexdigest(), "files": len(files), "raw_bytes": raw_bytes,
            "compressed_bytes": len(packed), "archiver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def package(protocol, run, out):
    protocol, run, out = Path(protocol).absolute(), Path(run).absolute(), Path(out).absolute()
    report = audit(protocol, run)
    out.mkdir(parents=True, exist_ok=True)
    if (out / "audit.json").exists() or (out / "evidence.tar.gz").exists():
        raise ValueError("publish to a new evidence destination")
    if (out / "protocol.json").exists():
        if (out / "protocol.json").read_bytes() != protocol.read_bytes():
            raise ValueError("destination protocol differs")
    else:
        (out / "protocol.json").write_bytes(protocol.read_bytes())
    metadata = archive_run(run, out)
    write_new(out / "audit.json", report)
    rows = report["rows"]
    lines = ["# Development coverage", "",
             "These are implementation and resource checks on an already-exposed development scene per task, all at high reasoning effort. They are not held-out rankings or paper headline results.", "",
             f"Audited episodes: **{len(rows)}**. Native task successes: **{sum(r['success'] for r in rows)}/{len(rows)}**. Client requests: **{report['requests']}**. Reported total tokens: **{report['total_tokens']:,}**.", "",
             "| Method | Successes | Requests | Input | Cached input | Output | Reported reasoning* | Protocol seconds, all attempts |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for method in METHODS:
        selected = [r for r in rows if r["method"] == method]
        def total(field):
            if any(r["usage"][field]["unknown_records"] for r in selected):
                return "unknown"
            return f"{sum(r['usage'][field]['known_sum'] for r in selected):,}"
        times = [r["timing"]["protocol_return_time_s"] for r in selected]
        time_text = "unknown" if any(v is None for v in times) else f"{sum(times):.2f}"
        lines.append(f"| {method} | {sum(r['success'] for r in selected)}/{len(selected)} | {sum(r['requests'] for r in selected)} | "
                     + " | ".join(total(f) for f in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"))
                     + f" | {time_text} |")
    lines.extend(["", "*Reported reasoning is a subset of output usage, not an additional token charge. Cached input is a subset of input. No tariff or dollar-cost estimate is asserted.", "",
                  "## Mechanism coverage", ""])
    for row in rows:
        if row["method"] in ("react", "cap"):
            lines.append(f"- {row['task']} / {row['method']}: explicit thought actions {row.get('explicit_think_actions')}; "
                         f"request roles {json.dumps(row['roles'], sort_keys=True)}.")
    failures = [r for r in rows if not r["success"]]
    lines.extend(["", "## Unsuccessful tasks", ""])
    for row in failures:
        lines.append(f"- {row['task']} / {row['method']}: runtime status `{row['status']}`, {row['env_steps']} environment steps, {row['requests']} requests. Inspect its raw trace before assigning a cause.")
    if not failures:
        lines.append("No task failures in this development slice. This does not establish equivalence or a 100% population success rate.")
    lines.extend(["", "## Resource planning", "",
                  f"At this slice's mean reported total usage, 2,700 episodes would use approximately **{round(report['total_tokens'] / len(rows) * 2700):,} tokens**. "
                  "This is a planning extrapolation, not a bound: it uses high-effort, clean, known-seed episodes; new scenes, lower efforts and robustness conditions can change usage. Cache-adjusted cost and service latency cannot be inferred from total tokens alone.", "",
                  "All attempts, helper calls, raw provider receipts, initial-state fingerprints, actual actions and native verdicts are retained. The independent auditor recomputed usage and checked within-scene information, runtime and initial-state parity. Ordinary policy failures were not replaced.", ""])
    (out / "findings.md").write_bytes("\n".join(lines).encode())
    metadata["publisher_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    write_new(out / "archive.json", metadata)
    (out / "README.md").write_bytes(("# Development evidence package\n\n"
        "See [findings](findings.md), [audit](audit.json), [protocol](protocol.json), and [archive metadata](archive.json).\n\n"
        "`evidence.tar.gz` contains the complete run directory. Extract into a new directory and rerun:\n\n"
        "```bash\npython scripts/audit_agent_evaluation_development.py "
        "--protocol PATH/TO/protocol.json --run PATH/TO/EXTRACTED_RUN --out NEW_AUDIT.json\n```\n\n"
        "Source hashes are frozen in the protocol. Development evidence does not fill formal test-table cells.\n").encode())
    return {"episodes": len(rows), "successes": sum(r["success"] for r in rows), **metadata}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(package(args.protocol, args.run, args.out)))
