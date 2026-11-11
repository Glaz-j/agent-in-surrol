"""Freeze failed-case diagnostics; each variant pays for its complete prefix."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.efficiency import ROOT
from repro.stress.suite import implementation as runtime_identity
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock


def implementation():
    return {"runtime": runtime_identity(), "sources": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(__file__).parent.glob("*.py"))}}


def choose_event(trace):
    eligible = []
    for index,event in enumerate(trace):
        if event["name"] not in ("move_to", "move_to_both"):
            continue
        outcome = event.get("returned", {}).get("log", {}).get("result", {})
        outcomes = [outcome] if "reached" in outcome else [outcome.get("first", {}), outcome.get("second", {})]
        if any(o.get("reached") is False for o in outcomes) and not event["after"][0]["success"] and not event["after"][0]["truncated"]:
            eligible.append((index, any(s["holding"] for s in event["after"])))
    if not eligible:
        return None
    return next((index for index,holding in eligible if holding), eligible[0][0])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--source-audit", type=Path, required=True)
    p.add_argument("--source-root", type=Path, required=True)
    p.add_argument("--variants", nargs="+", choices=("baseline", "extra2", "extra4", "fast2"), default=["baseline", "extra2", "extra4", "fast2"])
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    report = read(args.source_audit)
    if not report["complete_valid"]:
        raise ValueError("independent source audit required")
    cases, skipped = [], []
    for row in report["episodes"]:
        if row["policy"] != "p0" or row["success"]:
            continue
        source = args.source_root.resolve() / row["id"]
        if hashlib.sha256((source / "result.json").read_bytes()).hexdigest() != row["result_sha256"]:
            raise ValueError("audited result changed")
        event = choose_event(read(source / "public_trace.json"))
        if event is None:
            skipped.append({"id": row["id"], "reason": "no unfinished nonterminal motion"})
            continue
        for variant in args.variants:
            cases.append({"id": row["id"]+"_"+variant, "source": str(source), "event": event,
                          "variant": variant, "source_result_sha256": row["result_sha256"]})
    manifest = {"schema": "prefix-counterfactual-suite-v1", "cases": cases, "skipped": skipped,
                "source_audit_sha256": hashlib.sha256(args.source_audit.read_bytes()).hexdigest(),
                "implementation": implementation(), "watchdog_s": 150, "split": "development",
                "note": "Fresh reset per alternative, all prefix cost counted; fixed primitive suffix, not resumed Python or saveState."}
    manifest["sha256"] = digest(manifest)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bundle = ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("manifest drift")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print(json.dumps({"planned": len(cases), "skipped": skipped}))
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                process = read(folder / "process.json")
                if process["exit_code"] != 0 or process["timed_out"]:
                    raise RuntimeError("terminal replay failure needs inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            command = [sys.executable, "-m", "repro.counterfactual.episode", "--source", case["source"], "--event", str(case["event"]),
                       "--variant", case["variant"], "--bundle", str(bundle), "--out", str(folder)]
            process = run_process(command, ROOT, folder / "process.log", 150)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id":case["id"], "success":result.get("success"), "steps":result.get("env_steps"), "process":process}), flush=True)
            if process["exit_code"] != 0 or process["timed_out"]:
                raise RuntimeError("replay/diagnostic failure retained; stop before alternatives")


if __name__ == "__main__":
    main()
