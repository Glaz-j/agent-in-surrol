"""Independently check episode artifacts and summarize motion/cost diagnostics."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import statistics


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def audit(root, reference=None):
    root = Path(root)
    manifest = read(root / "manifest.json")
    need(manifest["sha256"] == digest({k: v for k, v in manifest.items() if k != "sha256"}), "manifest hash")
    rows, errors, missing, parity = [], [], [], []
    pairs = defaultdict(list)
    for case in manifest["cases"]:
        folder = root / case["id"]
        if not (folder / "result.json").exists() or not (folder / "process.json").exists():
            missing.append(case["id"])
            continue
        try:
            result = read(folder / "result.json")
            process = read(folder / "process.json")
            need(process["exit_code"] == 0 and not process["timed_out"], "process failed")
            need(result["error"] is None and result["status"] == "completed", "execution not completed")
            need(all(result[key] == case[key] for key in ("task", "seed", "condition", "policy")), "case identity")
            need(result["source_bundle_sha256"] == manifest["bundle_sha256"], "source bundle")
            need(result["implementation_sha256"] == digest(manifest["implementation"]), "implementation drift")
            need(read(folder / "implementation.json") == manifest["implementation"], "implementation body")
            if case["policy"] == "candidate":
                candidate = read(folder / "candidate.json")
                candidate_hash = digest({k: v for k, v in candidate.items() if k != "candidate_sha256"})
                need(candidate_hash == candidate["candidate_sha256"] == case["candidate_sha256"], "candidate identity")
                need(result["policy_sha256"] == digest(candidate), "executed candidate identity")
            for relative, expected in result["evidence_sha256"].items():
                target = (folder / relative).resolve()
                need(target.is_relative_to(folder.resolve()), "artifact path escaped episode")
                need(hashlib.sha256(target.read_bytes()).hexdigest() == expected, "artifact changed: " + relative)
            spec = read(folder / "scenario.json")
            need(spec in manifest["scenarios"] and digest(spec) == result["scenario_sha256"], "scenario drift")
            actions = read(folder / "actions.json")
            need(len(actions) == result["env_steps"] == result["action_count"], "action accounting")
            need(0 <= len(actions) <= 50, "native horizon")
            paths = [0.0] * len(result["path_world_per_arm"])
            for step, action in enumerate(actions):
                need(action["step"] == step, "action step order")
                for channel, (requested, applied) in enumerate(zip(action["requested"], action["applied"])):
                    expected = requested * (.5 if case["condition"] == "attenuation" and 6 <= step < 12 and channel % 5 < 3 else 1.0)
                    need(math.isclose(applied, expected, abs_tol=1e-12), "wrong action intervention")
                for arm, (before, after) in enumerate(zip(action["tip_before"], action["tip_after"])):
                    paths[arm] += math.dist(before, after)
            for measured, claimed in zip(paths, result["path_world_per_arm"]):
                need(math.isclose(measured, claimed, abs_tol=1e-12), "path measurement")
            final = read(folder / "final_state.json")
            need(bool(final[0]["success"]) == result["success"], "public/backend outcome mismatch")
            need(math.isclose(sum(paths)/final[0]["world_scale"], result["path_m_total"], abs_tol=1e-12), "path scale")
            need(result["model_calls"] == result["input_tokens"] == result["output_tokens"] == 0, "offline costs")
            if case["condition"] == "clean" and case["policy"] == "p0" and reference:
                old = Path(reference) / f"{case['task']}_s{case['seed']}"
                prior = read(old / "result.json")
                for key in ("initial_scene_sha256", "initial_observation_sha256", "initial_images", "response_sequence_sha256", "env_steps"):
                    need(result[key] == prior[key], "native parity mismatch: " + key)
                need(result["success"] == prior["environment_success"], "native outcome parity")
                def normalized_ledger(path):
                    return [{k: v for k, v in json.loads(line).items() if k not in ("started_at", "elapsed_s")}
                            for line in path.read_text().splitlines()]
                need(normalized_ledger(folder / "calls.jsonl") == normalized_ledger(old / "calls.jsonl"), "primitive command/result parity")
                parity.append(case["id"])
            trace = read(folder / "public_trace.json")
            failed_reaches = []
            primitive_profile = []
            for event in trace:
                outcome = event.get("returned", {}).get("log", {}).get("result", {})
                used = event["after"][0]["step"]-event["before"][0]["step"]
                primitive_profile.append({"tool": event["name"], "steps": used})
                if outcome.get("reached") is False:
                    failed_reaches.append({"tool": event["name"], "step": event["after"][0]["step"],
                                           "final_dist": outcome.get("final_dist")})
            row = {key: result[key] for key in ("task", "seed", "condition", "policy", "success", "env_steps", "path_m_total", "execution_s", "total_wall_s")}
            row.update(id=case["id"], failed_reaches=failed_reaches, primitive_profile=primitive_profile,
                       method=case.get("method", case["policy"]), replicate=case.get("replicate"),
                       process_wall_s=process.get("wall_s"),
                       result_sha256=hashlib.sha256((folder / "result.json").read_bytes()).hexdigest())
            rows.append(row)
            pairs[(case["task"], case["seed"], case["condition"])].append(result)
        except Exception as exc:
            errors.append({"id": case["id"], "error": str(exc)})
    for key, group in pairs.items():
        for field in ("initial_scene_sha256", "initial_observation_sha256", "scenario_sha256"):
            if len({r[field] for r in group}) > 1:
                errors.append({"case": list(key), "error": "pair mismatch: " + field})
    groups = defaultdict(list)
    for row in rows:
        groups[(row["method"], row["replicate"], row["task"], row["condition"])].append(row)
    summary = []
    for (method, replicate, task, condition), group in sorted(groups.items()):
        good = [r for r in group if r["success"]]
        summary.append({"policy": group[0]["policy"], "method": method, "replicate": replicate, "task": task, "condition": condition,
                        "n": len(group), "successes": len(good),
                        "mean_steps_all": statistics.mean(r["env_steps"] for r in group),
                        "mean_steps_success": statistics.mean(r["env_steps"] for r in good) if good else None,
                        "mean_path_m_success": statistics.mean(r["path_m_total"] for r in good) if good else None})
    return {"schema": "efficiency-audit-v1", "manifest_sha256": manifest["sha256"],
            "complete_valid": not errors and not missing and len(rows) == len(manifest["cases"]),
            "planned": len(manifest["cases"]), "valid": len(rows), "missing": missing,
            "errors": errors, "native_parity_verified": parity, "summary": summary, "episodes": rows,
            "notes": ["Development calibration, not independent confirmation.",
                      "Expert failure does not prove impossibility; no failed scenes excluded.",
                      "Timing includes per-step instrumentation; comparisons require the same instrumentation.",
                      "process_wall_s includes validation, dependency hashing and startup; total_wall_s begins after preflight.",
                      "Historical parity checks primitive commands/results and initial states; old low-level actions were not archived."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    report = audit(args.root, args.reference)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False, allow_nan=False)
    print(json.dumps({k: report[k] for k in ("complete_valid", "planned", "valid", "errors", "native_parity_verified")}))
    return 0 if report["complete_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
