"""Dispatch the frozen matrix, distinguishing native terminal outcomes from faults."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.confirmation.protocol import validate_freeze
from repro.offline.bundle import read, write_new
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process


def terminal_outcome(case, process, result):
    """Malformed native replies and in-runtime wall limits remain measured outcomes.

    The unchanged episode CLI uses exit 2 for those statuses. They are accepted
    only with a complete result, no provider/host error and no outer watchdog kill.
    """
    if process["timed_out"] or not result or result.get("error") or result.get("accounting",{}).get("provider_failed"):
        return False
    if process["exit_code"]==0 and result.get("status")=="completed":
        return True
    return bool(case["policy"]=="online" and process["exit_code"]==2 and result.get("status") in ("malformed","timeout"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    freeze=validate_freeze(args.freeze)
    subprocess.run([sys.executable,"-m","repro.confirmation.suite","--stage","confirmation",
                    "--freeze",str(args.freeze.resolve()),"--out",str(args.out.resolve())],cwd=ROOT,check=True)
    root=args.out.resolve()
    manifest=read(root / "manifest.json")
    if manifest["cases"]!=freeze["cases"] or manifest["freeze_sha256"]!=freeze["sha256"]:
        raise ValueError("dispatch matrix differs from freeze")
    dispatch={"schema":"confirmation-dispatch-v1","runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "freeze_sha256":freeze["sha256"],"lanes":"even/odd offline and even/odd online case indices",
              "native_terminal_statuses":["completed","malformed","timeout"]}
    with suite_lock(root):
        if (root / "dispatch.json").exists():
            if read(root / "dispatch.json")!=dispatch:
                raise ValueError("dispatch implementation changed; explicit continuation record required")
        else:
            write_new(root / "dispatch.json",dispatch)
        stop=threading.Event()
        offline=[c for c in manifest["cases"] if not c["configuration"]["model_call_cap"]]
        online=[c for c in manifest["cases"] if c["configuration"]["model_call_cap"]]
        lanes=[offline[::2],offline[1::2],online[::2],online[1::2]]
        def worker(lane):
            try:
                for case in lane:
                    if stop.is_set():
                        return
                    folder=root / case["id"]
                    if (folder / "process.json").exists():
                        result=read(folder / "result.json") if (folder / "result.json").exists() else {}
                        if not terminal_outcome(case,read(folder / "process.json"),result):
                            raise RuntimeError("unresolved terminal fault; no resampling")
                        continue
                    if folder.exists():
                        raise RuntimeError("unclassified attempt; inspect live process")
                    calls=case["configuration"]["model_call_cap"]
                    command=[sys.executable,str(ROOT / "scripts/run_with_local_proxy.py"),"repro.confirmation.episode"] if calls else [sys.executable,"-m","repro.confirmation.episode"]
                    command += ["--stage","confirmation","--freeze",str(args.freeze.resolve()),
                                "--bundle",str(ROOT / case["bundle_path"]),"--out",str(folder)]
                    for key in ("task","seed","condition","policy"):
                        command += ["--"+key,str(case[key])]
                    process=run_process(command,ROOT,folder / "process.log",930 if calls else 150)
                    write_new(folder / "process.json",process)
                    result=read(folder / "result.json") if (folder / "result.json").exists() else {}
                    print(json.dumps({"id":case["id"],"success":result.get("success"),"status":result.get("status"),
                                      "steps":result.get("env_steps"),"calls":result.get("accounting",{}).get("model_calls"),
                                      "process":process}),flush=True)
                    if not terminal_outcome(case,process,result):
                        raise RuntimeError("runtime/provider fault retained; dispatch stopped for inspection")
            except BaseException:
                stop.set()
                raise
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures=[pool.submit(worker,lane) for lane in lanes]
            for future in futures:
                future.result()


if __name__=="__main__":
    main()
