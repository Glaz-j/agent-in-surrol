"""Replay frozen query allocation; probe selection on unqueried development scenes."""
import argparse
import hashlib
import json
from pathlib import Path

from test_allocation import METHODS, select


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plan():
    root = Path(__file__).resolve().parents[1]
    return {"schema": "allocation-replay-plan-v1", "methods": list(METHODS), "budget_caps": [8,16,32,64],
            "query_seeds": [0,1,2], "probe_seeds": [3], "random_scheduler_seeds": list(range(16)),
            "baseline_audit_sha256": sha(root / "results/efficiency-recovery-20261112/calibration/audit.json"),
            "generation_manifest_sha256": sha(root / "runs/efficiency-generation-v1-20261112/manifest.json"),
            "implementation": {p.name:sha(p) for p in (Path(__file__), Path(__file__).with_name("test_allocation.py"))},
            "note": "Offline allocation replay; all scenes are development. Scheduler seeds are not new robot scenes or model generations."}


def replay(config, screen, screen_root, generation):
    if not screen["complete_valid"] or not generation["complete_valid"]:
        raise ValueError("complete independent screen/generation audits required")
    root = Path(__file__).resolve().parents[1]
    baseline = read(root / "results/efficiency-recovery-20261112/calibration/audit.json")
    source_manifest = read(root / "runs/efficiency-generation-v1-20261112/manifest.json")
    if generation["manifest_sha256"] != source_manifest["sha256"]:
        raise ValueError("generation audit source")
    usable = {r["id"]:r for r in generation["attempts"] if r["usable_candidate"]}
    screen_manifest = read(Path(screen_root) / "manifest.json")
    encoded = json.dumps({k:v for k,v in screen_manifest.items() if k != "sha256"},
                         sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    if hashlib.sha256(encoded).hexdigest() != screen_manifest["sha256"] or screen_manifest["sha256"] != screen["manifest_sha256"]:
        raise ValueError("screen manifest identity")
    screen_cases = {case["id"]:case for case in screen_manifest["cases"]}
    matrix, task_slots = {}, {}
    for row in screen["episodes"]:
        slot = f"{row['task']}_{row['method']}_r{row['replicate']}"
        if slot not in usable or screen_cases[row["id"]]["candidate_sha256"] != usable[slot]["candidate_sha256"]:
            raise ValueError("screen is not the frozen generated candidate pool")
        result_path = Path(screen_root) / row["id"] / "result.json"
        if sha(result_path) != row["result_sha256"]:
            raise ValueError("audited result changed")
        result = read(result_path)
        if result["success"] != row["success"] or result["env_steps"] != row["env_steps"]:
            raise ValueError("audit/result outcome mismatch")
        key = (slot,row["seed"],row["condition"])
        if key in matrix:
            raise ValueError("duplicate matrix entry")
        matrix[key] = row
        task_slots.setdefault(row["task"], set()).add(slot)
    reports = []
    for task, candidates in sorted(task_slots.items()):
        candidates = sorted(candidates)
        prior = [r for r in baseline["episodes"] if r["task"] == task and r["policy"] == "p0"]
        # Scene ordering depends solely on previously audited P0 outcomes.
        ordered = sorted((r for r in prior if r["seed"] in config["query_seeds"]),
                         key=lambda r: (r["success"], -r["env_steps"], r["seed"], r["condition"]))
        scene_map = {f"s{r['seed']}_{r['condition']}": (r["seed"],r["condition"]) for r in ordered}
        probe = [(r["seed"],r["condition"]) for r in prior if r["seed"] in config["probe_seeds"]]
        if len(scene_map) != 9 or len(probe) != 3 or set(scene_map.values()) & set(probe):
            raise ValueError("query/probe separation")
        for candidate in candidates:
            if any((candidate,*scene) not in matrix for scene in [*scene_map.values(),*probe]):
                raise ValueError("incomplete candidate result grid")
        task_generations = [r for r in generation["attempts"] if r["task"] == task]
        known = [r["tokens"]["total_tokens"] for r in task_generations if r["tokens"] is not None]
        construction = {"generation_attempts": len(task_generations), "reported_tokens": sum(known),
                        "unknown_usage_attempts": len(task_generations)-len(known)}
        for method in METHODS:
            scheduler_seeds = config["random_scheduler_seeds"] if method == "random" else [0]
            for cap in config["budget_caps"]:
                for scheduler_seed in scheduler_seeds:
                    query = lambda candidate,scene: matrix[(candidate,*scene_map[scene])]
                    outcome = select(candidates, list(scene_map), cap, method, query, scheduler_seed)
                    # Probe is deliberately accessed only after query selection ends.
                    selected = outcome["selected"]
                    probe_rows = [matrix[(selected,*scene)] for scene in probe]
                    queried_rows = [matrix[(r["candidate"],*scene_map[r["scene"]])] for r in outcome["ledger"]]
                    reports.append({"task": task, **outcome, "construction_cost": construction,
                                    "probe_n": len(probe_rows), "probe_successes": sum(r["success"] for r in probe_rows),
                                    "probe_success_steps": sum(r["env_steps"] for r in probe_rows if r["success"]),
                                    "query_environment_steps": sum(r["env_steps"] for r in queried_rows),
                                    "query_plus_probe_evaluations": outcome["queries"]+len(probe_rows)})
        fixed_slot = task+"_independent_r0"
        if fixed_slot in candidates:
            rows = [matrix[(fixed_slot,*scene)] for scene in probe]
            reports.append({"task": task, "method": "single_unselected", "selected": fixed_slot, "queries": 0,
                            "probe_n": len(rows), "probe_successes": sum(r["success"] for r in rows),
                            "construction_cost": {"generation_attempts": 1, "reported_tokens": usable[fixed_slot]["tokens"]["total_tokens"]}})
    return {"schema": "allocation-replay-v1", "plan": config, "screen_manifest_sha256": screen["manifest_sha256"],
            "generation_manifest_sha256": generation["manifest_sha256"], "results": reports,
            "notes": ["Simulation evaluations have already been performed; these are counterfactual query counts, not measured wall-time savings.",
                      "Probe seed 3 is unqueried by the selector but historically exposed; not an independent confirmation set.",
                      "Construction costs are shared across budget/method replays and must not be summed repeatedly.",
                      "Halving may use less than its maximum cap; compare actual queries as well as caps."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--screen-audit", type=Path)
    p.add_argument("--screen-root", type=Path)
    p.add_argument("--generation-audit", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    expected = plan()
    if args.prepare:
        args.plan.parent.mkdir(parents=True, exist_ok=True)
        with args.plan.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(expected, handle, indent=2)
        print(json.dumps({"prepared": True, "plan_sha256": sha(args.plan)}))
        return
    if not all((args.screen_audit,args.screen_root,args.generation_audit,args.out)):
        p.error("screen audit/root, generation audit and output required")
    config = read(args.plan)
    if config != expected:
        raise ValueError("frozen plan/source drift")
    result = replay(config, read(args.screen_audit), args.screen_root, read(args.generation_audit))
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps({"replays": len(result["results"]), "out": str(args.out)}))


if __name__ == "__main__":
    main()
