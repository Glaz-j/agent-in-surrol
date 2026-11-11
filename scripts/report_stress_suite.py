"""Independent artifact, intervention, pairing and zero-inference cost audit."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode())


def need(ok, message):
    if not ok:
        raise ValueError(message)


def validate_actions(actions, spec, n_arms):
    total = 0.0
    attenuation = spec["attenuation"]
    for index, action in enumerate(actions):
        need(action["step"] == index, "action order")
        need(len(action["requested"]) == len(action["applied"]) == n_arms*5, "action dimensions")
        need(len(action["tip_before"]) == len(action["tip_after"]) == n_arms, "tip dimensions")
        active = attenuation and attenuation["start_step"] <= index < attenuation["stop_step_exclusive"]
        for k,(before, after) in enumerate(zip(action["requested"], action["applied"])):
            gain = attenuation["gain"] if active and k % 5 < 3 else 1.0
            need(math.isclose(before*gain, after, abs_tol=1e-12), "intervention schedule")
        total += sum(math.dist(a,b) for a,b in zip(action["tip_before"], action["tip_after"]))
    return total


def audit(root, reference_roots=None):
    root = Path(root)
    manifest = read(root / "manifest.json")
    need(manifest["sha256"] == digest({k:v for k,v in manifest.items() if k != "sha256"}), "manifest identity")
    need(len({c["id"] for c in manifest["cases"]}) == len(manifest["cases"]), "duplicate cases")
    rows, errors, pending, parity = [], [], [], []
    initial = {}
    for case in manifest["cases"]:
        folder = root / case["id"]
        if not (folder / "result.json").exists() or not (folder / "process.json").exists():
            pending.append(case["id"])
            continue
        try:
            result, process = read(folder / "result.json"), read(folder / "process.json")
            need(process["exit_code"] == 0 and not process["timed_out"], "episode process")
            need(result["status"] == "completed" and result["error"] is None, "episode runtime")
            for key in ("task", "seed", "condition", "policy", "method", "blocks", "candidate_sha256"):
                need(result[key] == case[key], "case mismatch: "+key)
            need(result["source_bundle_sha256"] == manifest["source_bundle_sha256"], "source bundle")
            need(result["implementation_sha256"] == digest(manifest["implementation"]), "implementation identity")
            need(read(folder / "implementation.json") == manifest["implementation"], "recorded implementation")
            required = {"actions.json", "public_trace.json", "final_state.json", "scenario.json", "blocks.json"}
            need(required <= result["evidence_sha256"].keys(), "required evidence")
            for name, expected in result["evidence_sha256"].items():
                path = (folder / name).resolve()
                need(path.is_relative_to(folder.resolve()), "artifact escapes episode")
                need(sha(path.read_bytes()) == expected, "changed artifact: "+name)
            spec = read(folder / "scenario.json")
            need(spec in manifest["scenarios"] and digest(spec) == result["scenario_sha256"], "scenario identity")
            need(spec["condition"] == case["condition"], "scenario selection")
            states, actions = read(folder / "final_state.json"), read(folder / "actions.json")
            need(0 <= len(actions) == result["env_steps"] == result["action_count"] <= 50, "episode steps")
            need(result["success"] == states[0]["success"], "backend/public success")
            path_world = validate_actions(actions, spec, len(states))
            need(math.isclose(path_world/states[0]["world_scale"], result["path_m_total"], abs_tol=1e-12), "path metric")
            need(digest(read(folder / "blocks.json")["responses"]) == result["response_sequence_sha256"], "program blocks")
            if case["candidate_sha256"]:
                candidate = read(folder / "candidate.json")
                need(candidate["candidate_sha256"] == case["candidate_sha256"] == digest({k:v for k,v in candidate.items() if k != "candidate_sha256"}), "candidate checksum")
            else:
                need(not (folder / "candidate.json").exists(), "unexpected candidate")
            accounting = result["accounting"]
            need(result["model_calls"] == accounting["model_calls"] == accounting["total_tokens"] == accounting["model_wait_s"] == 0, "offline accounting")
            if case["method"] != "expert":
                decisions = [json.loads(line) for line in (folder / "arbitration/decisions.jsonl").read_text().splitlines()]
                need(not any(row["action"] == "model" for row in decisions), "unexpected model call")
                need(sum(row["action"] == "local_retry" for row in decisions) == accounting["local_retries"] <= 2, "retry accounting")
                if case["method"] == "fixed":
                    need(accounting["local_retries"] == 0, "fixed program modified")
            key = (case["task"], case["seed"], case["condition"])
            fingerprint = (result["initial_scene_sha256"], result["initial_observation_sha256"])
            need(key not in initial or initial[key] == fingerprint, "unpaired initial state")
            initial[key] = fingerprint
            if reference_roots and case["condition"] == "clean" and case["policy"] != "speed_retry":
                task, seed, policy = case["task"], case["seed"], case["policy"]
                if policy in ("p0", "expert"):
                    reference = Path(reference_roots["calibration"]) / f"{task}_s{seed}_clean_{policy}"
                elif policy == "speed":
                    reference = Path(reference_roots["parameters"]) / f"{task}_parameters_r1_s{seed}_clean"
                else:
                    reference = Path(reference_roots["adaptive"]) / f"{task}_s{seed}_clean_{case['method']}_{case['blocks']}_b0"
                prior = read(reference / "result.json")
                for field in ("success", "env_steps", "initial_scene_sha256", "initial_observation_sha256"):
                    need(result[field] == prior[field], "reference mismatch: "+field)
                need(actions == read(reference / "actions.json"), "reference action/trajectory mismatch")
                parity.append(case["id"])
            rows.append({**case, "success": result["success"], "env_steps": result["env_steps"],
                         "path_m_total": result["path_m_total"], "local_retries": accounting["local_retries"],
                         "execution_s": result["execution_s"], "process_wall_s": process["wall_s"],
                         "result_sha256": sha((folder / "result.json").read_bytes())})
        except Exception as exc:
            errors.append({"id": case["id"], "error": str(exc)})
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["policy"], row["condition"])].append(row)
    summary = [{"policy": p, "condition": c, "n": len(group), "successes": sum(r["success"] for r in group),
                "local_retries": sum(r["local_retries"] for r in group),
                "success_steps": sum(r["env_steps"] for r in group if r["success"])}
               for (p,c), group in sorted(grouped.items())]
    return {"schema": "stress-audit-v1", "manifest_sha256": manifest["sha256"],
            "complete_valid": not errors and not pending, "planned": len(manifest["cases"]),
            "valid": len(rows), "errors": errors, "pending": pending, "exact_action_parity": parity,
            "summary": summary, "episodes": rows, "model_calls": 0,
            "note": "Known development scenes; stress expert failures remain included; no confirmation claim."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--parity", action="store_true")
    args = p.parse_args()
    references = {"calibration": "runs/efficiency-calibration-v1-20261112", "parameters": "runs/efficiency-parameters-screen-v1-20261112",
                  "adaptive": "runs/adaptive-offline-screen-v1-20261112"} if args.parity else None
    report = audit(args.root, references)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({k:report[k] for k in ("complete_valid", "planned", "valid", "errors", "exact_action_parity", "summary")}))
    return 0 if report["complete_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
