"""Artifact audit for native-runtime arbitration and exact block parity."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
import sys
from pathlib import Path


ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from scripts.report_stress_suite import validate_actions
from repro.scheduled.transport import CONTROL_TOOL, parse_proposal
from repro.guarded.blocks import segment

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode())


def need(condition, message):
    if not condition:
        raise ValueError(message)


def audit(root, reference=None, local_reference=None):
    root = Path(root)
    manifest = read(root / "manifest.json")
    need(manifest["sha256"] == digest({k:v for k,v in manifest.items() if k != "sha256"}), "manifest identity")
    rows, errors, missing, parity = [], [], [], []
    for case in manifest["cases"]:
        folder = root / case["id"]
        if not (folder / "result.json").exists() or not (folder / "process.json").exists():
            missing.append(case["id"])
            continue
        try:
            result, process = read(folder / "result.json"), read(folder / "process.json")
            need(process["exit_code"] == 0 and not process["timed_out"], "episode process")
            need(result["error"] is None and result["status"] == "completed", "episode runtime")
            need(all(result[k] == case[k] for k in ("task", "seed", "condition", "method", "blocks", "max_model_calls")), "case identity")
            need(result["source_bundle_sha256"] == manifest["source_bundle_sha256"], "source identity")
            need(result["implementation_sha256"] == digest(manifest["implementation"]), "implementation drift")
            need(read(folder / "implementation.json") == manifest["implementation"], "implementation record")
            required = {"actions.json", "final_state.json", "public_trace.json", "blocks.json", "calls.jsonl", "generation.json", "scenario.json"}
            need(required <= set(result["evidence_sha256"]), "missing required evidence hashes")
            for relative, expected in result["evidence_sha256"].items():
                path = (folder / relative).resolve()
                need(path.is_relative_to(folder.resolve()), "artifact escaped episode")
                need(sha(path.read_bytes()) == expected, "artifact changed: " + relative)
            need(digest(read(folder / "blocks.json")["responses"]) == result["response_sequence_sha256"], "recorded block sequence")
            spec = read(folder / "scenario.json")
            need(spec in manifest["scenarios"] and digest(spec) == result["scenario_sha256"], "scenario identity")
            actions, states = read(folder / "actions.json"), read(folder / "final_state.json")
            need(result["env_steps"] == len(actions) == result["action_count"] and len(actions) <= 50, "step count")
            need(result["success"] == states[0]["success"], "backend/public outcome")
            path_length = validate_actions(actions,spec,len(states))
            need(math.isclose(path_length/states[0]["world_scale"],result["path_m_total"],abs_tol=1e-12),"path accounting")
            accounting = result["accounting"]
            need(not accounting["provider_failed"], "provider failed; unknown outcome/cost")
            model_records = accounting["model_records"]
            active_plan=read(folder / "blocks.json")["responses"]
            revision=0
            replacements=0
            need(len(model_records) == accounting["model_calls"] <= case["max_model_calls"], "model call budget")
            for index, record in enumerate(model_records, 1):
                model = folder / "arbitration" / f"model_{index:02d}"
                need(read(model / "record.json") == record, "provider record changed")
                need(sha((model / "request.body").read_bytes()) == record["request_sha256"], "provider request hash")
                need(sha((model / "response.body").read_bytes()) == record["response_sha256"], "provider response hash")
                request, response = read(model / "request.body"), read(model / "response.body")
                need(request["model"] == response["model"] == "gpt-6-astra", "provider model")
                need(request["max_tokens"] == 8192 and request["reasoning_effort"] == "high", "model settings")
                usage = response["usage"]
                tokens = {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"],
                          "total_tokens": usage["total_tokens"],
                          "cached_input_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
                          "reasoning_output_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")}
                need(tokens == record["tokens"], "provider usage record")
                if case["method"]!="online":
                    need(request["tools"]==[CONTROL_TOOL],"shared controller interface")
                    if record.get("proposal_valid"):
                        proposal,plan=parse_proposal(response,result["task"],result["source_bundle_sha256"],result["source_policy_sha256"])
                        saved=read(model / "proposal.json")
                        need(saved["proposal"]==proposal and saved["previous_plan_sha256"]==digest(active_plan),"active plan ancestry")
                        need(saved["previous_revision"]==revision,"plan revision order")
                        if plan is not None:
                            active_plan,mapping=segment(plan,"guarded")
                            need(saved["responses"]==active_plan and saved["mapping"]==mapping and saved["next_plan_sha256"]==digest(active_plan),"reconstructed replacement")
                            revision+=1
                            replacements+=1
                    else:
                        need(result["protocol_error"] and index==len(model_records),"invalid proposal stops without retry")
                need(tokens["input_tokens"] + tokens["output_tokens"] == tokens["total_tokens"], "provider total")
            for field in ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens"):
                values = [record["tokens"][field] for record in model_records]
                expected = sum(values) if all(v is not None for v in values) else None
                need(accounting[field] == expected, "aggregate usage")
            decisions = [json.loads(line) for line in (folder / "arbitration/decisions.jsonl").read_text().splitlines()]
            need(sum(d["action"] == "local_retry" for d in decisions) == accounting["local_retries"] <= 2, "local retry accounting")
            need(sum(d["action"] == "model" for d in decisions) == accounting["model_calls"], "model decisions")
            need(accounting["plan_replacements"]==replacements,"replacement accounting")
            if case["method"]=="periodic":
                last=0
                for decision in decisions:
                    if decision["action"]=="model":
                        need(decision["cached_motion_count"]>=last+2,"periodic inference cadence")
                        last=decision["cached_motion_count"]
            if case["method"] == "fixed":
                need(accounting["model_calls"] == accounting["local_retries"] == 0, "fixed policy intervened")
                if reference:
                    prior_folder = Path(reference) / f"{case['task']}_s{case['seed']}_{case['condition']}_p0"
                    prior = read(prior_folder / "result.json")
                    for field in ("success", "env_steps", "initial_scene_sha256", "initial_observation_sha256"):
                        need(result[field] == prior[field], "fixed parity: " + field)
                    need(actions == read(prior_folder / "actions.json"), "low-level action/trajectory parity")
                    parity.append(case["id"])
            if case["method"]=="local_contract" and local_reference:
                prior_folder=Path(local_reference) / f"{case['task']}_s{case['seed']}_{case['condition']}_contract_guarded"
                prior=read(prior_folder / "result.json")
                for field in ("success","env_steps","initial_scene_sha256","initial_observation_sha256","scenario_sha256"):
                    need(result[field]==prior[field],"local contract parity: "+field)
                need(actions==read(prior_folder / "actions.json"),"local contract exact actions")
                need(states==read(prior_folder / "final_state.json"),"local contract final states")
                need(accounting["local_retries"]==prior["accounting"]["local_retries"],"local retry count parity")
                parity.append(case["id"])
            rows.append({**case, "success": result["success"], "valid_success": result["success"] and not result["protocol_error"],
                         "protocol_error":result["protocol_error"],"plan_replacements":replacements,"env_steps": result["env_steps"],
                         "path_m_total": result["path_m_total"], "model_calls": accounting["model_calls"],
                         "local_retries": accounting["local_retries"], "total_tokens": accounting["total_tokens"],
                         "model_wait_s": accounting["model_wait_s"], "process_wall_s": process["wall_s"],
                         "result_sha256": sha((folder / "result.json").read_bytes())})
        except Exception as exc:
            errors.append({"id": case["id"], "error": str(exc)})
    groups = defaultdict(list)
    for row in rows:
        groups[(row["method"], row["blocks"], row["max_model_calls"])].append(row)
    summary = [{"method": key[0], "blocks": key[1], "max_model_calls": key[2], "n": len(group),
                "successes": sum(r["valid_success"] for r in group),"invalid_proposals":sum(bool(r["protocol_error"]) for r in group),"plan_replacements":sum(r["plan_replacements"] for r in group), "model_calls": sum(r["model_calls"] for r in group),
                "local_retries": sum(r["local_retries"] for r in group)} for key, group in sorted(groups.items())]
    return {"schema": "scheduled-audit-v1", "complete_valid": not errors and not missing,
            "manifest_sha256": manifest["sha256"], "planned": len(manifest["cases"]), "valid": len(rows),
            "errors": errors, "missing": missing, "exact_action_parity": parity, "summary": summary, "episodes": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--reference", type=Path)
    p.add_argument("--local-reference",type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    report = audit(args.root, args.reference,args.local_reference)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
    print(json.dumps({k: report[k] for k in ("complete_valid", "planned", "valid", "errors", "exact_action_parity", "summary")}))
    return 0 if report["complete_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
