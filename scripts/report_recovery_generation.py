"""Provider/candidate audit plus the additional recover(ctx) module contract."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.report_efficiency_generation import audit, read, sha
from repro.recovery.contract import helper_code


def report(root):
    root=Path(root)
    result=audit(root)
    manifest=read(root / "manifest.json")
    slots={s["id"]:s for s in manifest["slots"]}
    for row in result["attempts"]:
        row["usable_helper"]=False
        row["target_case"]=slots[row["id"]]["target_case"]
        if not row["usable_candidate"]:
            continue
        try:
            candidate=read(root / "attempts" / row["id"] / "generation/candidate.json")
            code=helper_code(candidate)
            row.update(usable_helper=True,helper_code_sha256=sha(code.encode()))
        except (ValueError,SyntaxError) as exc:
            row["helper_contract_error"]=str(exc)
    result["schema"]="recovery-generation-audit-v1"
    result["usable_helpers"]=sum(r["usable_helper"] for r in result["attempts"])
    result["helper_contract_rejections"]=sum(r["usable_candidate"] and not r["usable_helper"] for r in result["attempts"])
    result["note"]+=" Helper structure validity is not robot recovery success."
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=report(args.root)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(result,handle,indent=2)
    print(json.dumps({k:result[k] for k in ("complete_valid","terminal","usable_helpers","helper_contract_rejections","errors","tokens")}))
    return 0 if result["complete_valid"] else 2


if __name__=="__main__":
    main()
