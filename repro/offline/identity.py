"""Full offline/evaluator/dependency identity, independent of result commits."""
import hashlib
import json
from pathlib import Path

from . import ROOT
from repro.paired.suite import source_identity, runtime_environment


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def implementation_identity():
    files = sorted(p for p in Path(__file__).parent.rglob("*")
                   if p.is_file() and p.suffix in (".py", ".md") and "__pycache__" not in p.parts)
    entries = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    auditors = {relative: hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
                for relative in ("scripts/report_paired_suite.py", "scripts/report_astra_suite.py")}
    return {"schema": "pyrua-surrol-offline-implementation-v1",
            "offline_sources": {"sha256": digest(entries), "files": entries},
            "source_auditor_sha256": digest(auditors), "source_auditor_files": auditors,
            "paired_sources": source_identity(ROOT), "environment": runtime_environment()}
