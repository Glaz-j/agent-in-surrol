"""Run the declared three-part guarded ablation after its completed smoke gate."""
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
    if not gate["complete_valid"] or gate["valid"]!=6:
        raise ValueError("six completed diagnostic audits required")
    gate_root=ROOT / "runs/guarded-contact-smoke-v1-20261112"
    manifest=json.loads((gate_root / "manifest.json").read_text(encoding="utf-8"))
    if gate["manifest_sha256"]!=manifest["sha256"]:
        raise ValueError("gate identifies another diagnostic")
    for row in gate["episodes"]:
        if hashlib.sha256((gate_root / row["id"] / "result.json").read_bytes()).hexdigest()!=row["result_sha256"]:
            raise ValueError("audited diagnostic changed")
    # This gate checks valid execution, not a favorable success threshold.
    experiments=[("runs/guarded-factorial-v1-20261112","guarded",["flags","retry","contract","speed_contract"]),
                 ("runs/guarded-monitor-only-v1-20261112","adaptive",["contract"]),
                 ("runs/guarded-short-flags-v1-20261112","short",["flags"])]
    print(json.dumps({"gate_sha256":hashlib.sha256(args.gate.read_bytes()).hexdigest(),"experiments":experiments}),flush=True)
    for out,blocks,policies in experiments:
        subprocess.run([sys.executable,"-m","repro.guarded.suite","--out",out,"--blocks",blocks,
                        "--policies",*policies,"--run"],cwd=ROOT,check=True)


if __name__=="__main__":
    main()
