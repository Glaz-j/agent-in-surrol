"""Audit repeated source replay against independently audited native ledgers."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.cohort.bundle import read, verify, digest, need, DECLARED_SEEDS
from repro.paired.suite import TASKS


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ledger(path):
    return [{k:v for k,v in json.loads(line).items() if k not in ("started_at", "elapsed_s")}
            for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def audit(root):
    manifest = read(root / "manifest.json")
    need(digest({k:v for k,v in manifest.items() if k != "sha256"}) == manifest["sha256"], "manifest digest")
    need(len(manifest["cases"]) == 20 and {(c["task"], c["seed"]) for c in manifest["cases"]} ==
         {(t,s) for t in TASKS for s in DECLARED_SEEDS}, "all twenty source replays required")
    rows, errors = [], []
    for case in manifest["cases"]:
        folder = root / case["id"]
        if not (folder / "process.json").exists():
            continue
        try:
            bundle_path = ROOT / f"results/efficiency-recovery-20261112/sources/native-seed{case['seed']}.json"
            bundle = read(bundle_path)
            verify(bundle)
            need(bundle["bundle_sha256"] == case["bundle_sha256"], "source bundle differs")
            need(bundle["implementation"] == manifest["implementation"]["native"], "source implementation differs")
            process, result = read(folder / "process.json"), read(folder / "result.json")
            need(process["exit_code"] == 0 and not process["timed_out"] and result["error"] is None,
                 "terminal replay process error")
            need(result["task"] == case["task"] and result["seed"] == case["seed"] and
                 result["bundle_sha256"] == bundle["bundle_sha256"], "result selection differs")
            for relative, expected in result["evidence_sha256"].items():
                need(sha(folder / relative) == expected, "replay evidence changed: " + relative)
            source = bundle["policies"][case["task"]]
            source_folder = ROOT / "runs/astra-paired-200-20261107" / source["source_cell_id"]
            for relative in ("result.json", "calls.jsonl"):
                need(sha(source_folder / relative) == source["source_evidence_sha256"][relative], "native source changed")
            native = read(source_folder / "result.json")
            for key in ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images"):
                need(result[key] == source["source_pair_evidence"][key], "native initial condition differs: " + key)
            need(result["environment_success"] == source["source_environment_success"] and
                 result["env_steps"] == source["source_development_cost"]["counts"]["env_steps"], "native outcome/steps differ")
            need(result["max_episode_steps"] == (500 if case["task"] == "ActiveTrack" else 50), "native horizon differs")
            need(ledger(folder / "calls.jsonl") == ledger(source_folder / "calls.jsonl"), "native primitive ledger differs")
            dispatch = [json.loads(line) for line in (folder / "dispatch.jsonl").read_text(encoding="utf-8").splitlines()]
            need(len(dispatch) == result["recorded_responses_consumed"] == len(source["responses"]), "incomplete assistant replay")
            for index, (record, response) in enumerate(zip(dispatch, source["responses"]), 1):
                need(record["index"] == index and record["source_response_sha256"] == digest(response), "dispatch order differs")
                need(record["usage"] == {"prompt_tokens":0, "completion_tokens":0, "total_tokens":0}, "replay usage differs")
            need(all(result[k] == 0 for k in ("evaluation_model_calls", "evaluation_tokens", "network_requests")), "replay model accounting differs")
            rows.append({"id":case["id"], "task":case["task"], "source_seed":case["seed"],
                         "success":result["environment_success"], "env_steps":result["env_steps"],
                         "native_primitive_ledger_equal":True, "result_sha256":sha(folder / "result.json")})
        except Exception as exc:
            errors.append({"id":case["id"], "error":str(exc)})
    return {"schema":"cohort-native-parity-audit-v1", "manifest_sha256":manifest["sha256"],
            "planned":20, "valid":len(rows), "complete_valid":len(rows)==20 and not errors,
            "errors":errors, "episodes":rows,
            "notes":["Native source records have primitive ledgers, not every physics action; this is exact primitive-call parity, not a claim of low-level action-byte equality.",
                     "Initial state/image/trajectory hashes, source sequence, native horizon, outcome and environment steps are also matched."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    report = audit(args.root)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({k:report[k] for k in ("planned", "valid", "complete_valid", "errors")}))
    return 0 if report["complete_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
