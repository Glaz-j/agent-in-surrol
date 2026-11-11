"""Pair independently audited development candidates with the frozen P0 bank."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import statistics


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def compare(baseline, screen, baseline_root, screen_root):
    if not baseline["complete_valid"] or not screen["complete_valid"]:
        raise ValueError("both complete audits required")
    originals = {(r["task"], r["seed"], r["condition"]): r for r in baseline["episodes"] if r["policy"] == "p0"}
    groups = defaultdict(list)
    for row in screen["episodes"]:
        prior = originals[(row["task"], row["seed"], row["condition"])]
        pair = []
        for item, root in ((prior, baseline_root), (row, screen_root)):
            path = Path(root) / item["id"] / "result.json"
            if hashlib.sha256(path.read_bytes()).hexdigest() != item["result_sha256"]:
                raise ValueError("audited result changed")
            pair.append(read(path))
        for field in ("initial_scene_sha256", "initial_observation_sha256", "scenario_sha256", "source_bundle_sha256"):
            if pair[0][field] != pair[1][field]:
                raise ValueError("pair mismatch: " + field)
        if pair[0]["implementation_sha256"] != pair[1]["implementation_sha256"]:
            raise ValueError("evaluator changed between baseline and candidate")
        groups[(row["method"], row["replicate"])].append((prior, row))
    output = []
    for (method, replicate), pairs in sorted(groups.items()):
        common = [(a,b) for a,b in pairs if a["success"] and b["success"]]
        base_steps = sum(a["env_steps"] for a,b in common)
        new_steps = sum(b["env_steps"] for a,b in common)
        base_path = sum(a["path_m_total"] for a,b in common)
        new_path = sum(b["path_m_total"] for a,b in common)
        output.append({"method": method, "replicate": replicate, "n": len(pairs),
            "baseline_successes": sum(a["success"] for a,b in pairs), "candidate_successes": sum(b["success"] for a,b in pairs),
            "fixed_failures": [b["id"] for a,b in pairs if not a["success"] and b["success"]],
            "regressions": [b["id"] for a,b in pairs if a["success"] and not b["success"]],
            "common_success_pairs": len(common), "baseline_steps_paired": base_steps, "candidate_steps_paired": new_steps,
            "step_reduction_fraction_paired": 1-new_steps/base_steps if base_steps else None,
            "baseline_path_m_paired": base_path, "candidate_path_m_paired": new_path,
            "path_reduction_fraction_paired": 1-new_path/base_path if base_path else None,
            "per_task": [{"task": task, "n": sum(b["task"] == task for a,b in pairs),
                          "successes": sum(b["success"] for a,b in pairs if b["task"] == task)}
                         for task in sorted({b["task"] for a,b in pairs})]})
    return {"schema": "efficiency-paired-screen-v1", "baseline_manifest": baseline["manifest_sha256"],
            "screen_manifest": screen["manifest_sha256"], "groups": output,
            "notes": ["Known development scenes; no confirmation/generalization claim.",
                      "Motion reductions use common successful pairs, with repaired failures reported separately.",
                      "Three perturbations share each base scene; they are not independent seeds.",
                      "Each generation/parameter replicate is reported separately; no per-scene best-of selection."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline-audit", type=Path, required=True)
    p.add_argument("--screen-audit", type=Path, required=True)
    p.add_argument("--baseline-root", type=Path, required=True)
    p.add_argument("--screen-root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = compare(read(args.baseline_audit), read(args.screen_audit), args.baseline_root, args.screen_root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result["groups"]))


if __name__ == "__main__":
    main()
