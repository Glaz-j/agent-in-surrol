"""Complete the declared call-budget grid, reusing the twelve pilot episodes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gate",type=Path,required=True)
    args=p.parse_args()
    gate=json.loads(args.gate.read_text(encoding="utf-8"))
    root=ROOT / "runs/scheduled-online-pilot-v1-20261112"
    manifest=json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if not gate["complete_valid"] or gate["valid"]!=12 or gate["manifest_sha256"]!=manifest["sha256"]:
        raise ValueError("complete twelve-episode pilot audit required")
    for row in gate["episodes"]:
        if hashlib.sha256((root / row["id"] / "result.json").read_bytes()).hexdigest()!=row["result_sha256"]:
            raise ValueError("audited pilot changed")
    # Gate is execution/accounting validity, not a selected success threshold.
    methods=["periodic","trigger_flags","hybrid_contract","online"]
    matrices=[("runs/scheduled-zero-fixed-v1-20261112",0,[1,2],["fixed"],None),
              ("runs/scheduled-zero-local-rest-v1-20261112",0,[1,2],["local_contract"],["NeedlePick","PegTransfer"]),
              ("runs/scheduled-budget1-v1-20261112",1,[1,2],methods,None),
              ("runs/scheduled-budget2-rest-v1-20261112",2,[2],methods,None),
              ("runs/scheduled-budget4-v1-20261112",4,[1,2],methods,None)]
    print(json.dumps({"gate_sha256":hashlib.sha256(args.gate.read_bytes()).hexdigest(),"matrices":matrices}),flush=True)
    for out,budget,seeds,selected,tasks in matrices:
        command=[sys.executable,"-m","repro.scheduled.suite","--out",out,"--max-model-calls",str(budget),
                 "--seeds",*[str(s) for s in seeds],"--conditions","attenuation_strong","--methods",*selected,"--run"]
        if tasks:
            command += ["--tasks",*tasks]
        subprocess.run(command,cwd=ROOT,check=True)


if __name__=="__main__":
    main()
