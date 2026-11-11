"""Combine audited, reused P0 reference episodes with the factorial screen."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from report_stress_suite import read, sha, digest, need


def load(audit_path, root):
    report = read(audit_path)
    need(report["complete_valid"], "complete artifact audit required")
    manifest = read(Path(root) / "manifest.json")
    need(manifest["sha256"] == report["manifest_sha256"] == digest({k:v for k,v in manifest.items() if k != "sha256"}), "audited manifest changed")
    for row in report["episodes"]:
        path = Path(root) / row["id"] / "result.json"
        need(sha(path.read_bytes()) == row["result_sha256"], "audited result changed")
        result = read(path)
        need(result["success"] == row["success"] and result["env_steps"] == row["env_steps"], "audit/result mismatch")
        yield row, result


def compare(baselines, screen_audit, screen_root):
    original = {}
    for audit_path, root in baselines:
        for row,result in load(audit_path, root):
            if row["policy"] != "p0":
                continue
            key = (row["task"], row["seed"], row["condition"])
            need(key not in original, "duplicate reference episode")
            original[key] = (row, result)
    groups = defaultdict(list)
    for row,result in load(screen_audit, screen_root):
        key = (row["task"], row["seed"], row["condition"])
        need(key in original, "missing paired P0 reference")
        prior_row, prior = original[key]
        for field in ("initial_scene_sha256", "initial_observation_sha256", "scenario_sha256", "source_bundle_sha256", "implementation_sha256"):
            need(result[field] == prior[field], "factorial pair differs: "+field)
        groups[row["policy"]].append((prior_row, row))
    expected = set(original)
    summary = []
    for policy, pairs in sorted(groups.items()):
        need({(b["task"],b["seed"],b["condition"]) for a,b in pairs} == expected and len(pairs) == len(expected), "unequal policy scene sets")
        common = [(a,b) for a,b in pairs if a["success"] and b["success"]]
        base_steps, new_steps = (sum(x[index]["env_steps"] for x in common) for index in (0,1))
        base_path, new_path = (sum(x[index]["path_m_total"] for x in common) for index in (0,1))
        summary.append({"policy": policy, "n": len(pairs), "baseline_successes": sum(a["success"] for a,b in pairs),
                        "successes": sum(b["success"] for a,b in pairs),
                        "fixed": [b["id"] for a,b in pairs if not a["success"] and b["success"]],
                        "regressed": [b["id"] for a,b in pairs if a["success"] and not b["success"]],
                        "common_success_pairs": len(common), "baseline_steps_paired": base_steps,
                        "candidate_steps_paired": new_steps,
                        "step_reduction_fraction": 1-new_steps/base_steps if base_steps else None,
                        "baseline_path_paired": base_path, "candidate_path_paired": new_path,
                        "local_retries": sum(b["local_retries"] for a,b in pairs),
                        "by_condition": [{"condition": c, "n": sum(b["condition"] == c for a,b in pairs),
                                          "successes": sum(b["success"] for a,b in pairs if b["condition"] == c)}
                                         for c in sorted({b["condition"] for a,b in pairs})]})
    return {"schema": "stress-factorial-comparison-v1", "baseline_episodes": len(original), "summary": summary,
            "references": [{"audit": str(a), "root": str(r), "audit_sha256": sha(Path(a).read_bytes())} for a,r in baselines],
            "screen_audit_sha256": sha(Path(screen_audit).read_bytes()),
            "note": "Development factorial; reused P0 episodes are charged once. Success counts remain separate from common-success speed changes."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", nargs=2, action="append", required=True, metavar=("AUDIT", "ROOT"))
    p.add_argument("--screen-audit", required=True, type=Path)
    p.add_argument("--screen-root", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    report = compare(args.baseline, args.screen_audit, args.screen_root)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps(report["summary"]))


if __name__ == "__main__":
    main()
