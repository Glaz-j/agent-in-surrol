"""Replay both complete source cohorts before independent evaluation."""
import argparse
import hashlib
from pathlib import Path
import sys

from .bundle import DECLARED_SEEDS, read, write_new, verify_runtime, digest
from repro.offline.identity import implementation_identity
from repro.paired.suite import TASKS, suite_lock
from repro.paired.process_watchdog import run_process

ROOT = Path(__file__).resolve().parents[2]


def implementation():
    return {"native":implementation_identity(), "cohort_sources":{
        p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(__file__).parent.glob("*.py"))}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    cases = []
    for seed in DECLARED_SEEDS:
        path = ROOT / f"results/efficiency-recovery-20261112/sources/native-seed{seed}.json"
        bundle = read(path)
        verify_runtime(bundle)
        for task in TASKS:
            cases.append({"id":f"{task}_source{seed}", "task":task, "seed":seed,
                          "bundle_path":str(path), "bundle_sha256":bundle["bundle_sha256"]})
    manifest = {"schema":"cohort-native-parity-suite-v1", "cases":cases,
                "implementation":implementation(), "budget_s":120, "watchdog_s":150}
    manifest["sha256"] = digest(manifest)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("source replay manifest drift")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print({"planned":len(cases)})
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                process = read(folder / "process.json")
                if process["exit_code"] != 0 or process["timed_out"] or not (folder / "result.json").exists():
                    raise RuntimeError("terminal source replay needs inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified source replay; inspect live process")
            command = [sys.executable, "-m", "repro.cohort.episode", "--bundle", case["bundle_path"],
                       "--task",case["task"],"--seed",str(case["seed"]),"--out",str(folder)]
            process = run_process(command, ROOT, folder / "process.log", 150)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print({"id":case["id"], "success":result.get("environment_success"),
                   "steps":result.get("env_steps"), "error":result.get("error"), "process":process}, flush=True)
            if process["exit_code"] != 0 or process["timed_out"] or result.get("error"):
                raise RuntimeError("source replay error retained; inspect")


if __name__ == "__main__":
    main()
