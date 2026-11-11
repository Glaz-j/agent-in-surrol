"""Compare all 240 predeclared cases, retaining source cohorts and failures."""
import argparse
from collections import defaultdict
import hashlib
from itertools import combinations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/efficiency-recovery-20261112"
TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve", "NeedleRegrasp",
         "PegTransfer", "BiPegTransfer", "ECMReach", "MisOrient", "StaticTrack", "ActiveTrack")
ECM = {"ECMReach", "MisOrient", "StaticTrack", "ActiveTrack"}
ARMS = ("p0", "speed", "recover", "fusion", "simple")
INPUTS = [(f"deployment-normal-r{s}-final-audit.json", f"deployment-normal-r{s}-v1-20261112") for s in (0, 1, 2)] + [
    (f"deployment-stress-r{s}-final-audit.json", f"deployment-stress-r{s}-v1-20261112") for s in (1, 2)]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def expected_cases():
    scenes = {(s, t, 3, "clean") for s in (0, 1, 2) for t in TASKS}
    scenes |= {(s, t, 3, c) for s in (1, 2) for t in ("NeedlePick", "PegTransfer", "BiPegTransfer")
               for c in ("position6", "attenuation_long", "attenuation_strong")}
    return {(*scene, arm) for scene in scenes for arm in ARMS}


def summarize(rows):
    """Paired descriptive effects; shared successes never replace the full denominator."""
    scenes = defaultdict(dict)
    for row in rows:
        key = (row["source"], row["task"], row["seed"], row["condition"])
        need(row["policy"] not in scenes[key], "duplicate scene/arm")
        scenes[key][row["policy"]] = row
    need(bool(scenes) and all(set(v) == set(ARMS) for v in scenes.values()), "incomplete five-arm scenes")
    arm_summary = []
    for arm in ARMS:
        group = [v[arm] for v in scenes.values()]
        arm_summary.append({"policy": arm, "n": len(group), "successes": sum(r["valid_success"] for r in group),
                            **{k: sum(r[k] for r in group) for k in (
                                "env_steps", "path_m_total", "public_state_queries", "local_retries", "model_calls", "total_tokens")}})
    pairs = []
    for left, right in combinations(ARMS, 2):
        shared = [v for v in scenes.values() if v[left]["valid_success"] and v[right]["valid_success"]]
        pairs.append({"left": left, "right": right, "n": len(scenes),
                      "right_gains": [list(k) for k, v in scenes.items() if not v[left]["valid_success"] and v[right]["valid_success"]],
                      "right_regressions": [list(k) for k, v in scenes.items() if v[left]["valid_success"] and not v[right]["valid_success"]],
                      "common_success_n": len(shared),
                      "common_success_costs": {arm: {field: sum(v[arm][field] for v in shared)
                          for field in ("env_steps", "path_m_total", "public_state_queries", "local_retries")}
                          for arm in (left, right)}})
    common = [v for v in scenes.values() if all(v[a]["valid_success"] for a in ARMS)]
    return {"scenes": len(scenes), "arms": arm_summary, "pairs": pairs,
            "all_arms_common_success_n": len(common),
            "all_arms_common_success_costs": {a: {f: sum(v[a][f] for v in common)
                for f in ("env_steps", "path_m_total", "public_state_queries", "local_retries")} for a in ARMS}}


def compare():
    rows, inputs, identities, fingerprints, seen = [], [], [], {}, set()
    for audit_name, root_name in INPUTS:
        audit_path, root = BASE / audit_name, ROOT / "runs" / root_name
        report, manifest = read(audit_path), read(root / "manifest.json")
        need(report["complete_valid"] and report["stage"] == "development", "complete development audit required")
        need(report["manifest_sha256"] == manifest["sha256"], "manifest changed after audit")
        identities.append(manifest["implementation"])
        for row in report["episodes"]:
            key = (row["source"], row["task"], row["seed"], row["condition"], row["policy"])
            need(key not in seen, "duplicate episode")
            seen.add(key)
            path = ROOT / row["result_path"]
            need(path.resolve() == (root / row["id"] / "result.json").resolve(), "result path differs")
            need(sha(path) == row["result_sha256"], "audited result changed")
            result = read(path)
            fp = {k: result[k] for k in ("initial_scene_sha256", "initial_observation_sha256", "initial_images",
                                         "trajectory_sha256", "scenario_sha256", "source_bundle_sha256")}
            need(fingerprints.setdefault(key[:-1], fp) == fp, "unpaired initial/source conditions")
            rows.append(row)
        inputs.append({"audit": audit_path.relative_to(ROOT).as_posix(), "sha256": sha(audit_path)})
    need(all(i == identities[0] for i in identities), "implementation differs between cohorts")
    need(seen == expected_cases(), "expected full 240-case development matrix")
    groups = {}
    for source in (0, 1, 2):
        for scope in ("normal_all", "normal_psm", "normal_ecm", "stress"):
            selected = [r for r in rows if r["source"] == source and (
                (scope == "stress" and r["condition"] != "clean") or
                (r["condition"] == "clean" and (scope == "normal_all" or
                 scope == "normal_psm" and r["task"] not in ECM or scope == "normal_ecm" and r["task"] in ECM)))]
            if selected:
                groups[f"source{source}/{scope}"] = summarize(selected)
    per_task = {f"source{s}/{t}": summarize([r for r in rows if r["source"] == s and r["task"] == t])
                for s in (0, 1, 2) for t in TASKS}
    return {"schema": "deployment-development-comparison-v1", "complete": True,
            "unique_episodes": len(rows), "implementation": identities[0], "inputs": inputs,
            "groups": groups, "per_task": per_task, "episodes": rows,
            "notes": ["All scenes are development-exposed; no confirmatory statistical claim.",
                      "Source cohorts differ in their original scene and prompts, not identical-prompt generation replicates.",
                      "ECM arms retain identical native programs; do not attribute their scores to PSM optimization.",
                      "All-attempt costs include failures; efficiency comparisons use explicitly shared successes.",
                      "Concurrent process times are not controlled latency measurements.",
                      "Source construction and screening costs belong in the separate aggregate cost ledger."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    report = compare()
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({"episodes": report["unique_episodes"], "groups": {k: v["arms"] for k, v in report["groups"].items()}}))


if __name__ == "__main__":
    main()
