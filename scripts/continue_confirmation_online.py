"""Continue unstarted online cases; retain explicitly listed provider-fault attempts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.confirmation.protocol import validate_freeze
from repro.offline.bundle import read,write_new
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from scripts.run_confirmation_matrix import terminal_outcome


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze",type=Path,required=True)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--continuation",type=Path,required=True)
    args=p.parse_args()
    freeze=validate_freeze(args.freeze)
    root=args.root.resolve()
    manifest=read(root/"manifest.json")
    record=read(args.continuation)
    if manifest["cases"]!=freeze["cases"] or record["freeze_sha256"]!=freeze["sha256"]:
        raise ValueError("continuation differs from frozen matrix")
    if record["runner_sha256"]!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise ValueError("continuation runner changed")
    retained=set()
    for evidence in record["retained_faults"]:
        folder=root/evidence["id"]
        for name,digest in evidence["files"].items():
            if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:
                raise ValueError("retained fault evidence changed")
        result=read(folder/"result.json")
        if result["status"]!="provider_error" or not result["accounting"]["provider_failed"]:
            raise ValueError("retained case is not a provider fault")
        retained.add(evidence["id"])
    online=[c for c in manifest["cases"] if c["configuration"]["model_call_cap"]>0]
    if not retained <= {c["id"] for c in online}:
        raise ValueError("retained non-online case")
    stop=threading.Event()
    def worker(lane):
        try:
            for case in lane:
                if stop.is_set():
                    return
                folder=root/case["id"]
                if case["id"] in retained:
                    continue
                if (folder/"process.json").exists():
                    result=read(folder/"result.json") if (folder/"result.json").exists() else {}
                    if not terminal_outcome(case,read(folder/"process.json"),result):
                        raise RuntimeError("new unresolved online attempt; no rerun")
                    continue
                if folder.exists():
                    raise RuntimeError("unclassified online attempt; inspect first")
                command=[sys.executable,str(ROOT/"scripts/run_with_local_proxy.py"),"repro.confirmation.episode",
                         "--stage","confirmation","--freeze",str(args.freeze.resolve()),
                         "--bundle",str(ROOT/case["bundle_path"]),"--out",str(folder)]
                for key in ("task","seed","condition","policy"):
                    command += ["--"+key,str(case[key])]
                process=run_process(command,ROOT,folder/"process.log",930)
                write_new(folder/"process.json",process)
                result=read(folder/"result.json") if (folder/"result.json").exists() else {}
                print(json.dumps({"id":case["id"],"success":result.get("success"),"status":result.get("status"),
                                  "calls":result.get("accounting",{}).get("model_calls"),"process":process}),flush=True)
                if not terminal_outcome(case,process,result):
                    raise RuntimeError("new online fault retained; online dispatch stopped")
        except BaseException:
            stop.set()
            raise
    # Offline continuation owns the root lock. This second lock is exclusively
    # for disjoint online folders; the original combined dispatcher cannot run
    # while the offline root lock is held.
    control=root/"online-continuation-control"
    control.mkdir(exist_ok=True)
    with suite_lock(control):
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(worker,online[i::2]) for i in (0,1)]
            for future in futures:
                future.result()


if __name__=="__main__":
    main()
