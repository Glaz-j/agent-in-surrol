"""Package audited reference-controller calibration without agent-score tuning."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.agent_evaluation_campaign.calibration_audit import audit
from repro.agent_evaluation.transport import write_new
from repro.paired.suite import TASKS
from scripts.publish_agent_evaluation_development import archive_run


def package(protocol, run, out):
    out = Path(out).absolute()
    report = audit(protocol, run)
    out.mkdir(parents=True, exist_ok=True)
    if (out / "audit.json").exists():
        raise ValueError("calibration audit already published")
    metadata = archive_run(run, out)
    metadata["publisher_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    write_new(out / "audit.json", report)
    write_new(out / "archive.json", metadata)
    lines = ["# Reference-controller attenuation calibration", "",
             "Sixty development executions; zero model requests. This is a feasibility check, not an agent ranking.", "",
             "| Task | Clean | Gain 0.75 | Gain 0.5 |", "|---|---:|---:|---:|"]
    for task in TASKS:
        counts = [sum(r["success"] for r in report["rows"] if r["case"]["task"] == task and r["case"]["gain"] == gain)
                  for gain in (1., .75, .5)]
        lines.append(f"| {task} | " + " | ".join(f"{count}/2" for count in counts) + " |")
    gain = report["selection"]["selected_gain"]
    lines.extend(["", f"Selected global gain: **{gain}**." if gain is not None else "**Neither registered gain qualified. The calibration is incomplete; no formal attenuation panel is authorized by this result.**", "",
                  "The auditor verified initial-state pairing, native environment verdicts, every requested/applied action transformation, intervention exposure and the preregistered selection rule. All reference failures remain in the table.", "",
                  "The selected condition, if any, demonstrates feasibility only on the two development seeds per task. It is not a guarantee for every formal scene. No formal agent result was used in the selection.", "",
                  "Raw receipts, actions, final states and process outcomes are in `evidence.tar.gz`; hashes and the complete recomputed selection are in `archive.json` and `audit.json`.", ""])
    (out / "findings.md").write_bytes("\n".join(lines).encode())
    return {"executions": report["executions"], "selected_gain": gain, **metadata}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(package(args.protocol, args.run, args.out)))
