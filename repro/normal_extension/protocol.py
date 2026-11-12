"""Fixed missing cases for the requested 100-scene normal evaluation."""
import hashlib
from pathlib import Path

from repro.confirmation.protocol import ARMS, ROOT, cases as original_cases, validate_freeze as validate_original
from repro.confirmation.program import configuration
from repro.deployment.suite import SOURCES
from repro.offline.bundle import read
from repro.offline.identity import digest
from repro.paired.suite import TASKS

STAGE = "normal_extension"
ORIGINAL_FREEZE = ROOT / "results/efficiency-recovery-20261112/confirmation-freeze-v1.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cases(stage=STAGE):
    if stage != STAGE:
        raise ValueError("extension stage required")
    bundles = {s: read(ROOT / SOURCES[s]) for s in (1, 2)}
    return [{"id": f"{t}_r{s}_s{k}_clean_{a}", "task": t, "source": s,
             "seed": k, "condition": "clean", "policy": a, "analysis_group": "normal",
             "bundle_path": SOURCES[s], "bundle_sha256": bundles[s]["bundle_sha256"],
             "configuration": configuration(t, a)}
            for s in (1, 2) for k in range(1003, 1010) for t in TASKS for a in ARMS]


def extension_identity():
    files = sorted(Path(__file__).parent.glob("*.py")) + [ROOT / p for p in (
        "scripts/run_normal_extension.py", "scripts/report_normal_extension.py",
        "scripts/compare_normal_extension.py", "docs/normal-extension-protocol-v1.md")]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in files}


def validate_manifest(path):
    m = read(path)
    if m.get("schema") != "normal-extension-manifest-v1" or m.get("stage") != STAGE:
        raise ValueError("extension manifest schema")
    if m["sha256"] != digest({k: v for k, v in m.items() if k != "sha256"}):
        raise ValueError("extension manifest digest")
    old = validate_original(ORIGINAL_FREEZE)
    if m["original_freeze_sha256"] != old["sha256"] or m["implementation"] != old["implementation"]:
        raise ValueError("original runtime changed")
    if m["cases"] != cases() or m["extension_identity"] != extension_identity():
        raise ValueError("extension code or selection changed")
    if len(m["cases"]) != 700 or {c["id"] for c in m["cases"]} & {c["id"] for c in original_cases("confirmation")}:
        raise ValueError("duplicate or overlapping cases")
    for item in m["evidence"]:
        if sha(ROOT / item["path"]) != item["sha256"]:
            raise ValueError("extension evidence changed")
    return m
