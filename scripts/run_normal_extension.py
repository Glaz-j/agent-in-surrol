"""Prepare or dispatch exactly 700 missing normal cases; never overwrite results."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.normal_extension.protocol import STAGE, ORIGINAL_FREEZE, cases, extension_identity, validate_manifest, sha
from repro.confirmation.protocol import validate_freeze
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from repro.stress.scenarios import specification
from scripts.run_confirmation_matrix import terminal_outcome


def prepare(root):
    old = validate_freeze(ORIGINAL_FREEZE)
    evidence = ["results/efficiency-recovery-20261112/confirmation-main-final-audit.json",
                "results/efficiency-recovery-20261112/confirmation-main-paired-final.json",
                "docs/normal-extension-protocol-v1.md"]
    m = {"schema": "normal-extension-manifest-v1", "stage": STAGE,
         "created_utc": datetime.now(timezone.utc).isoformat(),
         "preparation_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(),
         "original_freeze_sha256": old["sha256"], "implementation": old["implementation"],
         "extension_identity": extension_identity(), "cases": cases(),
         "scenarios": {"clean": specification("clean")},
         "lanes": 4, "selection": "Supplemental coverage after original results; no new blind-test claim.",
         "evidence": [{"path": p, "sha256": sha(ROOT / p)} for p in evidence]}
    m["sha256"] = digest(m)
    root.mkdir(parents=True, exist_ok=True)
    write_new(root / "manifest.json", m)
    validate_manifest(root / "manifest.json")
    print(json.dumps({"planned": len(m["cases"]), "sha256": m["sha256"]}))


def execute(root):
    manifest_path = root / "manifest.json"
    manifest = validate_manifest(manifest_path)
    # Require an already committed manifest; publishing precedes dispatch.
    rel = manifest_path.relative_to(ROOT).as_posix()
    published = subprocess.check_output(["git", "show", "origin/main:" + rel], cwd=ROOT)
    if json.loads(published) != manifest:
        raise ValueError("extension manifest must be published before execution")
    stop = threading.Event()
    def worker(lane):
        try:
            for case in lane:
                if stop.is_set():
                    return
                folder = root / case["id"]
                if (folder / "process.json").exists():
                    result = read(folder / "result.json") if (folder / "result.json").exists() else {}
                    if not terminal_outcome(case, read(folder / "process.json"), result):
                        raise RuntimeError("unresolved prior attempt; no automatic retry")
                    continue
                if folder.exists():
                    raise RuntimeError("unclassified or live attempt")
                command = [sys.executable, "-m", "repro.normal_extension.episode", "--manifest", str(manifest_path),
                           "--id", case["id"], "--out", str(folder)]
                process = run_process(command, ROOT, folder / "process.log", 150)
                write_new(folder / "process.json", process)
                result = read(folder / "result.json") if (folder / "result.json").exists() else {}
                print(json.dumps({"id": case["id"], "success": result.get("success"), "status": result.get("status"),
                                  "steps": result.get("env_steps"), "process": process}), flush=True)
                if not terminal_outcome(case, process, result):
                    raise RuntimeError("execution fault retained; dispatch stopped")
        except BaseException:
            stop.set()
            raise
    with suite_lock(root), ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(worker, manifest["cases"][i::4]) for i in range(4)]
        for future in futures:
            future.result()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    execute(args.out.resolve()) if args.run else prepare(args.out.resolve())


if __name__ == "__main__":
    main()
