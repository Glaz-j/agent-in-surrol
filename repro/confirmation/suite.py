"""Run the fixed matrix in disjoint lanes; never replace failed attempts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import threading

import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from repro.stress.scenarios import specification
from .protocol import ROOT, cases, implementation, validate_freeze


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stage", choices=("parity", "confirmation"), required=True)
    p.add_argument("--freeze", type=Path)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    freeze = None
    if args.stage == "confirmation":
        if args.freeze is None:
            p.error("published freeze required")
        freeze = validate_freeze(args.freeze)
    selected = cases(args.stage)
    conditions = sorted({c["condition"] for c in selected})
    manifest = {"schema":"confirmation-suite-v1", "stage":args.stage, "cases":selected,
        "implementation":implementation(), "scenarios":{c:specification(c) for c in conditions},
        "freeze_sha256":freeze["sha256"] if freeze else None,
        "freeze_path":args.freeze.resolve().relative_to(ROOT).as_posix() if freeze else None,
        "selection":"Complete predeclared matrix; fixed disjoint dispatch lanes, no outcome-dependent sampling."}
    manifest["sha256"] = digest(manifest)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("confirmation manifest drift")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print(json.dumps({"planned":len(selected), "sha256":manifest["sha256"]}))
            return
        stop = threading.Event()
        offline = [c for c in selected if not c["configuration"]["model_call_cap"]]
        online = [c for c in selected if c["configuration"]["model_call_cap"]]
        lanes = [offline[::2], offline[1::2], online[::2], online[1::2]]
        def worker(lane):
            try:
                for case in lane:
                    if stop.is_set():
                        return
                    folder = out / case["id"]
                    if (folder / "process.json").exists():
                        process = read(folder / "process.json")
                        if process["exit_code"] != 0 or process["timed_out"] or not (folder / "result.json").exists():
                            raise RuntimeError("terminal incomplete attempt requires inspection")
                        continue
                    if folder.exists():
                        raise RuntimeError("unclassified attempt; inspect live process before resuming")
                    calls = case["configuration"]["model_call_cap"]
                    prefix = [sys.executable,str(ROOT / "scripts/run_with_local_proxy.py"),"repro.confirmation.episode"] if calls else [sys.executable,"-m","repro.confirmation.episode"]
                    command = prefix + ["--bundle",str(ROOT / case["bundle_path"]),"--out",str(folder),"--stage",args.stage]
                    if freeze:
                        command += ["--freeze",str(args.freeze.resolve())]
                    for key in ("task","seed","condition","policy"):
                        command += ["--"+key,str(case[key])]
                    process = run_process(command, ROOT, folder / "process.log", 930 if calls else 150)
                    write_new(folder / "process.json", process)
                    r = read(folder / "result.json") if (folder / "result.json").exists() else {}
                    print(json.dumps({"id":case["id"],"success":r.get("success"),"steps":r.get("env_steps"),
                                      "error":r.get("error"),"process":process}),flush=True)
                    if process["exit_code"] != 0 or process["timed_out"] or r.get("error"):
                        raise RuntimeError("execution fault retained; inspect before continuation")
            except BaseException:
                stop.set()
                raise
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(worker,lane) for lane in lanes if lane]
            for future in futures:
                future.result()


if __name__ == "__main__":
    main()
