"""Audit native prefix equivalence and controlled primitive continuations."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from report_stress_suite import read, sha, digest, need, validate_actions


def audit(root):
    root = Path(root)
    manifest = read(root / "manifest.json")
    need(manifest["sha256"] == digest({k:v for k,v in manifest.items() if k != "sha256"}), "manifest identity")
    rows, errors, missing = [], [], []
    groups = defaultdict(list)
    for case in manifest["cases"]:
        folder = root / case["id"]
        if not (folder / "result.json").exists() or not (folder / "process.json").exists():
            missing.append(case["id"])
            continue
        try:
            result, process = read(folder / "result.json"), read(folder / "process.json")
            source_folder = Path(case["source"])
            # Windows audits can read WSL-mounted project paths directly.
            if not source_folder.exists() and case["source"].startswith("/mnt/e/"):
                source_folder = Path("E:/"+case["source"][7:])
            source = read(source_folder / "result.json")
            need(sha((source_folder / "result.json").read_bytes()) == case["source_result_sha256"] == result["source_result_sha256"], "source result changed")
            need(process["exit_code"] == 0 and not process["timed_out"], "process failed")
            need(result["status"] == "completed" and result["error"] is None and result["prefix_verified"], "prefix/runtime gate")
            need(result["checkpoint_event"] == case["event"] and result["variant"] == case["variant"], "case identity")
            need(result["implementation_sha256"] == digest(manifest["implementation"]), "implementation identity")
            for name, expected in result["evidence_sha256"].items():
                path = (folder / name).resolve()
                need(path.is_relative_to(folder.resolve()) and sha(path.read_bytes()) == expected, "artifact changed: "+name)
            source_trace = read(source_folder / "public_trace.json")
            source_actions = read(source_folder / "actions.json")
            actions, trace = read(folder / "actions.json"), read(folder / "public_trace.json")
            states = read(folder / "final_state.json")
            prefix_steps = source_trace[case["event"]]["after"][0]["step"]
            need(result["prefix_steps"] == prefix_steps and actions[:prefix_steps] == source_actions[:prefix_steps], "native prefix actions")
            saved = read(folder / "checkpoint.json")
            need(digest(saved) == result["checkpoint_sha256"] and saved["step"] == prefix_steps, "checkpoint identity")
            expected_commands = [(e["name"], e["arguments"]) for e in source_trace]
            intervention = read(folder / "intervention.json")
            if intervention:
                expected_commands.insert(case["event"]+1, (intervention["name"],intervention["arguments"]))
                actual_steps = trace[case["event"]+1]["after"][0]["step"] - prefix_steps
                need(actual_steps == result["intervention_steps"] <= intervention["arguments"]["max_steps"] <= 4, "intervention budget")
            else:
                need(result["intervention_steps"] == 0, "unexpected intervention steps")
            need([(e["name"],e["arguments"]) for e in trace] == expected_commands, "fixed suffix contract")
            spec = read(folder / "scenario.json")
            need(spec == read(source_folder / "scenario.json"), "source scenario")
            path = validate_actions(actions, spec, len(states)) / states[0]["world_scale"]
            need(abs(path-result["path_m_total"]) < 1e-12, "path metric")
            need(len(actions) == result["env_steps"] <= 50 and result["success"] == states[0]["success"], "backend outcome")
            need(result["model_calls"] == result["input_tokens"] == result["output_tokens"] == 0, "offline cost")
            if case["variant"] == "baseline":
                need(result["full_replay_verified"] and actions == source_actions, "full native replay")
                need(states == read(source_folder / "final_state.json"), "full final state")
            row = {**case, "success": result["success"], "env_steps": result["env_steps"],
                   "prefix_steps": prefix_steps, "intervention_steps": result["intervention_steps"],
                   "checkpoint_sha256": result["checkpoint_sha256"], "process_wall_s": process["wall_s"],
                   "prefix_wall_s": result["prefix_wall_s"], "execution_wall_s": result["execution_wall_s"],
                   "result_sha256": sha((folder / "result.json").read_bytes())}
            rows.append(row)
            groups[case["source_result_sha256"]].append(row)
        except Exception as exc:
            errors.append({"id":case["id"], "error":str(exc)})
    for key, group in groups.items():
        if len({r["checkpoint_sha256"] for r in group}) != 1:
            errors.append({"source_result_sha256":key, "error":"physical checkpoint differs across fresh-reset alternatives"})
    summary = [{"variant":variant, "n":sum(r["variant"] == variant for r in rows),
                "successes":sum(r["success"] for r in rows if r["variant"] == variant)}
               for variant in sorted({r["variant"] for r in rows})]
    return {"schema":"counterfactual-audit-v1", "complete_valid":not errors and not missing,
            "manifest_sha256":manifest["sha256"], "planned":len(manifest["cases"]), "valid":len(rows),
            "errors":errors, "pending":missing, "skipped":manifest["skipped"], "summary":summary, "episodes":rows,
            "total_environment_steps":sum(r["env_steps"] for r in rows),
            "total_replayed_prefix_steps":sum(r["prefix_steps"] for r in rows),
            "note":"Fresh-reset replay pays all prefix steps; unchanged primitive suffix is not resumed Python control flow."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=audit(args.root)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ("complete_valid","planned","valid","errors","summary","total_environment_steps","total_replayed_prefix_steps")}))
    return 0 if report["complete_valid"] else 2


if __name__ == "__main__":
    main()
