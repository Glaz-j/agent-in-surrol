"""Freeze algorithm, cases and analysis only after all required development gates."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.confirmation.protocol import cases, implementation
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest

BASE = ROOT / "results/efficiency-recovery-20261112"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exposure",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    evidence=[]
    required = [("deployment-development-paired-final.json","complete",240),
                ("library-runtime-development-final-audit.json","complete_valid",72),
                ("library-runtime-contract-development-final-audit.json","complete_valid",18),
                ("confirmation-parity-final-audit.json","complete_valid",30)]
    for filename,field,n in required:
        path=BASE / filename
        report=read(path)
        count=report.get("unique_episodes",report.get("valid"))
        if not report[field] or count != n:
            raise ValueError("complete gate required: "+filename)
        if filename == "confirmation-parity-final-audit.json" and report["implementation"] != implementation():
            raise ValueError("confirmation changed after parity gate")
        for row in report.get("episodes", []):
            if "result_path" in row and hashlib.sha256((ROOT / row["result_path"]).read_bytes()).hexdigest() != row["result_sha256"]:
                raise ValueError("audited gate result changed")
        evidence.append({"path":path.relative_to(ROOT).as_posix(),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    exposure=read(args.exposure)
    if not exposure["no_matching_local_metadata"] or exposure["range_start"]!=1000 or exposure["range_stop_exclusive"]!=1010:
        raise ValueError("reviewed seed exposure gate required")
    evidence.append({"path":args.exposure.resolve().relative_to(ROOT).as_posix(),"sha256":hashlib.sha256(args.exposure.read_bytes()).hexdigest()})
    protocol=ROOT / "docs/independent-confirmation-protocol-v1.md"
    evidence.append({"path":protocol.relative_to(ROOT).as_posix(),"sha256":hashlib.sha256(protocol.read_bytes()).hexdigest()})
    for filename in ("scripts/run_confirmation_matrix.py", "scripts/confirmation_statistics.py"):
        path=ROOT / filename
        evidence.append({"path":filename,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    selected=cases("confirmation")
    freeze={"schema":"confirmation-freeze-v1","created_utc":datetime.now(timezone.utc).isoformat(),
        "preparation_head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT).decode().strip(),
        "selected_algorithm":"fusion", "algorithm_definition":{
            "motion_factor":1.3,"motion_cap_m":.01,"checkpoints":"guarded", "monitor":"local_contract",
            "max_local_continuations":2,"continuation_step_cap":5,"reserved_tail_steps":2,
            "online_calls":0,"ecm":"unchanged native source program"},
        "selection_basis":"Complete development screen: complementary speed/recovery gains, no success advantage over simple flags; fewer retries descriptively. Generated-helper variants remain separately reported controls.",
        "implementation":implementation(),"cases":selected,"evidence":evidence,
        "analysis":{"primary":"Source-zero all-ten-task normal success and paired physical-step efficiency",
            "robustness":"Each source separately on all 36 declared manipulation stress scenes",
            "replication":"Sources one/two, 30 normal task/scene cases each; do not describe as identical-prompt replicates",
            "denominators":"Retain every declared case and every algorithm failure; infrastructure faults require explicit disposition",
            "efficiency":"Report all-attempt costs and separately pairwise/common-all-success steps and path length",
            "native_reference":"136 native-online episodes, 40 calls, unchanged paired native prompt and request bodies",
            "scheduling":"108 source-zero stress episodes, hybrid/periodic/trigger with two calls and shared explicit candidate-checker contract",
            "statistics":"Per-task and task-macro success; paired gains/regressions; exact paired discordance test and stratified paired bootstrap; no pooling source cohorts as independent model draws",
            "timing":"Concurrent process times are recorded; no controlled wall-speedup claim",
            "adaptation":"No changes to chosen algorithm, tests or stopping based on confirmation outcomes"}}
    freeze["sha256"]=digest(freeze)
    write_new(args.out,freeze)
    print(json.dumps({"cases":len(selected),"sha256":freeze["sha256"],"selected_algorithm":freeze["selected_algorithm"]}))


if __name__ == "__main__":
    main()
