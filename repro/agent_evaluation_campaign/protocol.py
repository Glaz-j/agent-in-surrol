"""Freeze formal inputs after independent development and calibration audits."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

from repro.agent_evaluation.study import sources as development_sources
from repro.agent_evaluation.transport import encode, write_new
from scripts.audit_agent_evaluation_development import audit as audit_development
from .calibration_audit import audit as audit_calibration
from .design import build_cases, batches, SCHEDULE_SEED

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sources():
    extra = {}
    for directory in (Path(__file__).parent, ROOT / "repro/agent_evaluation_panels"):
        extra.update({p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(directory.glob("*.py"))})
    for name in ("scripts/audit_agent_evaluation_development.py", "scripts/audit_confirmation_seed_exposure.py"):
        extra[name] = sha(ROOT / name)
    return {"agent_runtime": development_sources(), "campaign_and_panels": extra}


def reference(path):
    path = Path(path).absolute()
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path)}


def freeze(path, *, seed_audit_path, development_protocol, development_run, calibration_protocol, calibration_run):
    seed_audit = json.loads(Path(seed_audit_path).read_bytes())
    if (not seed_audit["no_matching_local_metadata"] or seed_audit["matches"] or seed_audit["errors"]
            or seed_audit["range_stop_exclusive"] - seed_audit["range_start"] != 10):
        raise ValueError("ten audited candidate seeds required")
    if seed_audit["auditor_sha256"] != sha(ROOT / "scripts/audit_confirmation_seed_exposure.py"):
        raise ValueError("seed auditor changed")
    if seed_audit["historical_audit_sha256"] != sha(ROOT / "docs/seed-provenance-audit-20261107.md"):
        raise ValueError("historical seed audit changed")
    seed_archive = Path(seed_audit_path).with_name("evidence.tar.gz")
    if sha(seed_archive) != seed_audit["archive_sha256"]:
        raise ValueError("seed inventory archive differs")
    dev = audit_development(development_protocol, development_run)
    if (dev["completed_episodes"] != 50 or not dev["initial_state_information_runtime_parity"]
            or len({(r["task"], r["method"]) for r in dev["rows"]}) != 50):
        raise ValueError("complete ten-task, five-method development audit required")
    dev_plan = json.loads(Path(development_protocol).read_bytes())
    current_runtime = development_sources()
    if dev_plan["sources"]["shared_sources_and_assets"] != current_runtime["shared_sources_and_assets"]:
        raise ValueError("native environment or common interface changed since development")
    for name, expected in dev_plan["sources"]["evaluation_sources"].items():
        if name != "repro/agent_evaluation/episode.py" and sha(ROOT / name) != expected:
            raise ValueError("agent mechanism changed since development: " + name)
    calibration = audit_calibration(calibration_protocol, calibration_run)
    gain = calibration["selection"]["selected_gain"]
    if gain not in (.5, .75):
        raise ValueError("no globally qualified attenuation condition")
    probe_path = ROOT / "results/evaluation-effort-probe-v1-20261117/audit.json"
    probe = json.loads(probe_path.read_bytes())
    for effort in ("low", "medium", "high"):
        if not any(r["effort"] == effort and r["phase"] == "continuation" and r["status"] == "completed" for r in probe["rows"]):
            raise ValueError("missing completed effort continuation probe")
    seeds = list(range(seed_audit["range_start"], seed_audit["range_stop_exclusive"]))
    cases = build_cases(seeds, gain)
    plan = {"schema": "surrol-agent-evaluation-formal-v1", "seeds": seeds,
            "selected_attenuation_gain": gain, "schedule_seed": SCHEDULE_SEED,
            "cases": cases, "batches": batches(cases), "planned_episodes": 2700,
            "model": "gpt-6-astra", "efforts": ["low", "medium", "high"],
            "max_requests_per_episode": 100, "agent_budget_s": 900, "requested_max_output_tokens": 8192,
            "local_retries": 0, "max_formal_client_requests": 270000,
            "reported_campaign_tokens_stop_after_episode": 300000000,
            "unknown_usage_stops_current_dispatch": True, "failed_formal_attempts_replaced": False,
            "token_threshold_is_not_upstream_hard_cap": True,
            "upstream_attempts_observable": False, "upstream_effort_execution_proven": False,
            "planning_extrapolation_total_tokens": round(dev["total_tokens"] / 50 * 2700),
            "planning_extrapolation_basis": "high-effort clean development mean; not a guarantee or billed cost",
            "formal_scene_instances": 100, "generation_repeat_instances": 20,
            "generation_repeat_seeds": seeds[:2], "cross_episode_memory": False,
            "information": "identical native structured state, geometry, knowledge and public action primitives; language alone differs in B1",
            "development_to_formal_adapter_change": "episode.py adds B1 instruction replacement and B2 recorder selection; unchanged clean path, method prompts, model transport and agent mechanisms",
            "source_evidence": {
                "seed_audit": reference(seed_audit_path), "seed_inventory_archive": reference(seed_archive),
                "effort_probe": reference(probe_path),
                "development_protocol": reference(development_protocol),
                "development_summary": reference(Path(development_run) / "summary.json"),
                "calibration_protocol": reference(calibration_protocol),
                "calibration_summary": reference(Path(calibration_run) / "summary.json"),
                "analysis_plan": reference(ROOT / "docs/surrol-agent-evaluation-analysis-plan-v1-20261117.md")},
            "development_audit_digest": hashlib.sha256(encode(dev)).hexdigest(),
            "calibration_audit_digest": hashlib.sha256(encode(calibration)).hexdigest(),
            "sources": sources()}
    plan["sha256"] = hashlib.sha256(encode(plan)).hexdigest()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_new(path, plan)
    return plan


def validate(path):
    plan = json.loads(Path(path).read_bytes())
    if hashlib.sha256(encode({k: v for k, v in plan.items() if k != "sha256"})).hexdigest() != plan["sha256"]:
        raise ValueError("formal protocol digest changed")
    if plan["schema"] != "surrol-agent-evaluation-formal-v1":
        raise ValueError("formal protocol schema changed")
    current = sources()
    if plan["sources"] != current:
        from .amendments import load
        load(Path(path).parent, plan, actual_sources=current, required=True)
    if plan["cases"] != build_cases(plan["seeds"], plan["selected_attenuation_gain"], schedule_seed=plan["schedule_seed"]):
        raise ValueError("formal cases or order differ")
    if plan["batches"] != batches(plan["cases"]):
        raise ValueError("formal batching differs")
    for item in plan["source_evidence"].values():
        if sha(ROOT / item["path"]) != item["sha256"]:
            raise ValueError("formal prerequisite evidence changed")
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    for flag in ("seed-audit-path", "development-protocol", "development-run", "calibration-protocol", "calibration-run"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = vars(parser.parse_args())
    path = args.pop("out")
    result = freeze(path, **args)
    print(json.dumps({"sha256": result["sha256"], "episodes": len(result["cases"])}))
