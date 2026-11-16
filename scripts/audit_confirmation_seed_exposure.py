"""Refresh structured local seed exposure without opening new simulator scenes.

This supplements the historical source/command audit; it does not replace it or
claim that unretained external-machine history has been searched.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"manifest.json","result.json","attempt.json","protocol.json","report.json",
         "config.json","summary.json","evaluation.json","initial.json"}


def seed_values(value, location=()):
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = key.lower().replace("-","_")
            if normalized in ("seed","seeds") or normalized.endswith(("_seed","_seeds")):
                numbers = [item] if type(item) is int else item if isinstance(item,list) else []
                for number in numbers:
                    if type(number) is int:
                        yield location+(key,), number
            yield from seed_values(item,location+(key,))
    elif isinstance(value,list):
        for index,item in enumerate(value):
            yield from seed_values(item,location+(index,))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=int,default=1000)
    p.add_argument("--stop",type=int,default=1010)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--include-ignored",action="store_true",help="include ignored and hidden retained metadata in the local inventory")
    args=p.parse_args()
    if args.start < 0 or args.stop <= args.start:
        p.error("invalid half-open seed range")
    command=["rg","--files"]
    if args.include_ignored:
        command.extend(["--hidden","--no-ignore"])
    command.extend(["-g","*.json","runs","results"])
    paths=subprocess.check_output(command,cwd=ROOT).decode().splitlines()
    selected=sorted(Path(path) for path in paths if Path(path).name in NAMES or Path(path).name.startswith("eval_"))
    inventory, matches, errors, known = [], [], [], set()
    for relative in selected:
        path=ROOT / relative
        try:
            raw=path.read_bytes()
            value=json.loads(raw)
            inventory.append({"path":relative.as_posix(),"sha256":hashlib.sha256(raw).hexdigest()})
            for location,number in seed_values(value):
                known.add(number)
                if args.start <= number < args.stop:
                    matches.append({"path":relative.as_posix(),"field":list(location),"value":number})
        except (OSError,ValueError) as exc:
            errors.append({"path":relative.as_posix(),"error_type":type(exc).__name__})
    prior=ROOT / "docs/seed-provenance-audit-20261107.md"
    report={"schema":"local-seed-exposure-refresh-v1","head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT).decode().strip(),
            "range_start":args.start,"range_stop_exclusive":args.stop,"files_inspected":len(inventory),
            "includes_ignored_and_hidden":args.include_ignored,
            "auditor_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "structured_seed_values":sorted(known),"matches":matches,"errors":errors,
            "no_matching_local_metadata":not matches and not errors,
            "historical_audit_sha256":hashlib.sha256(prior.read_bytes()).hexdigest(),
            "inventory_sha256":hashlib.sha256(json.dumps(inventory,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
            "inventory":inventory,
            "scope":["Current runs/results metadata JSON files with declared names or eval_ prefix; no simulator/model calls.",
                     "Historical audit covers implicit ranges in old code/commands. Seeds 0-99 remain development-exposed.",
                     "A seed value may refer to non-SurRoL or training RNGs; any hit requires review before confirmation.",
                     "No matching metadata is not proof of absence from deleted files, unretained logs or other machines.",
                     "This audit does not freeze an algorithm or authorize an outcome-dependent change of test cases."]}
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ("files_inspected","structured_seed_values","matches","errors","no_matching_local_metadata")}))
    return 0 if report["no_matching_local_metadata"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
