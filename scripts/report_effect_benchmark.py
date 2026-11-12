"""Full-effect benchmark audit, preserving native semantic checks and adding effect checks.

Copied from report_confirmation_suite.py to preserve its published identity.
Only extension selection, manifest/receipt validation and output schema differ.
"""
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
from repro.deployment.transport import CONTROL_TOOL, parse_proposal
from repro.confirmation.program import parameterize, ECM_TASKS
from repro.effect_benchmark.protocol import configuration
from repro.effect_benchmark.protocol import cases as declared_cases, validate_manifest
from repro.confirmation.transport import CONTRACT_MARKER
from repro.library_contract_runtime.transport import static_contract
from scripts.run_confirmation_matrix import terminal_outcome
from scripts.confirmation_infrastructure import registry, validate_fault, usage_parts
from repro.offline.bundle import verify as verify_original
from repro.cohort.bundle import verify as verify_cohort, SCHEMA as COHORT_SCHEMA
from repro.paired.suite import TASKS
from scripts.report_astra_suite import tracking_quality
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


def normalized_ledger(path):
    return [{k:v for k,v in json.loads(line).items() if k not in ("started_at","elapsed_s")}
            for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def validate_ecm_actions(actions,spec,task):
    need(spec["condition"] == "clean" and spec["attenuation"] is None and not any(spec["translation_m"]), "ECM must retain native physics")
    dimensions = 1 if task == "MisOrient" else 3
    total = 0.
    for index, action in enumerate(actions):
        need(action["step"] == index, "ECM action order")
        need(len(action["requested"]) == len(action["applied"]) == dimensions, "ECM action dimensions")
        need(action["requested"] == action["applied"], "ECM action altered")
        need(all(math.isfinite(x) for x in action["applied"]), "nonfinite ECM action")
        need(len(action["tip_before"]) == len(action["tip_after"]) == 1, "ECM tip count")
        total += math.dist(action["tip_before"][0],action["tip_after"][0])
    return total


def audit(root, disposition=None):
    root = Path(root)
    manifest = validate_manifest(root / "manifest.json")
    need(disposition is None, "extension contains no provider requests")
    for case in manifest["cases"]:
        folder = root / case["id"]
        if (folder / "result.json").exists() and (folder / "process.json").exists():
            receipt = read(folder / "benchmark_receipt.json")
            need(receipt["case_id"] == case["id"] and receipt["manifest_sha256"] == manifest["sha256"], "extension receipt case")
            need(receipt["result_sha256"] == sha((folder / "result.json").read_bytes()), "extension receipt result")
    need(manifest["sha256"] == digest({k:v for k,v in manifest.items() if k != "sha256"}), "manifest identity")
    need(manifest["cases"] == declared_cases(manifest["stage"]), "complete frozen case selection")
    if manifest["stage"] == "confirmation":
        freeze = read(ROOT / manifest["freeze_path"])
        need(freeze["sha256"] == digest({k:v for k,v in freeze.items() if k != "sha256"}), "freeze identity")
        need(freeze["sha256"] == manifest["freeze_sha256"] and freeze["implementation"] == manifest["implementation"], "freeze/runtime identity")
        need(freeze["cases"] == manifest["cases"], "freeze cases changed")
    if manifest["stage"] == "parity":
        need(len(manifest["cases"]) == 30 and {(c["task"],c["source"],c["seed"],c["policy"],c["condition"]) for c in manifest["cases"]} ==
             {(t,s,s,"p0","clean") for t in TASKS for s in (0,1,2)}, "complete native parity selection")
    need(len({c["id"] for c in manifest["cases"]}) == len(manifest["cases"]), "duplicate cases")
    fault_entries, disposition_evidence = registry(disposition, root, manifest)
    rows, errors, missing, parity = [], [], [], []
    source_cache = {}
    for case in manifest["cases"]:
        folder = root / case["id"]
        if not (folder / "result.json").exists() or not (folder / "process.json").exists():
            missing.append(case["id"])
            continue
        try:
            result, process = read(folder / "result.json"), read(folder / "process.json")
            # Recheck within the per-case snapshot: other lanes may finish
            # between the initial receipt scan and this checkpoint audit.
            receipt=read(folder/'benchmark_receipt.json')
            need(receipt['case_id']==case['id'] and receipt['manifest_sha256']==manifest['sha256'],'per-case benchmark receipt')
            need(receipt['result_sha256']==sha((folder/'result.json').read_bytes()),'per-case receipt result hash')
            infrastructure = validate_fault(fault_entries[case["id"]], result, process) if case["id"] in fault_entries else None
            need(infrastructure is not None or terminal_outcome(case, process, result), "episode process/runtime fault")
            need(result["split"] == manifest["stage"], "episode split")
            need(all(result[k] == case[k] for k in ("task", "seed", "condition", "policy")), "case identity")
            config = configuration(case["task"],case["policy"])
            need(case["configuration"] == result["configuration"] == config, "policy configuration")
            case = {**case, "method":config["method"], "blocks":config["blocks"], "max_model_calls":config["model_call_cap"]}
            need(all(result[k] == case[k] for k in ("method","blocks","max_model_calls")), "resolved policy differs")
            source_path=ROOT/case['bundle_path']
            if case['bundle_path'] not in source_cache:
                bundle=read(source_path)
                (verify_cohort if bundle.get('schema')==COHORT_SCHEMA else verify_original)(bundle)
                source_cache[case['bundle_path']]=(bundle,sha(source_path.read_bytes()))
            bundle=source_cache[case['bundle_path']][0]
            source = bundle["policies"][case["task"]]
            need(bundle["implementation"] == manifest["implementation"]["pilot"]["original"]["deployment"]["cohort"]["native"], "native source dependency identity")
            need(result["source_seed"] == source["source_seed"] == case["source"], "source seed identity")
            need(result["source_bundle_sha256"] == case["bundle_sha256"] == bundle["bundle_sha256"], "source identity")
            need(result["source_policy_sha256"] == digest(source), "source policy identity")
            transformed, changed = parameterize(source["responses"], case["task"], config["factor"])
            reconstructed, mapping = segment(transformed, config["blocks"])
            need(read(folder / "blocks.json") == {"responses":reconstructed,"mapping":mapping}, "full transformed source reconstruction")
            need(result["parameterized_calls"] == changed, "parameter change count")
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
            need(spec == manifest["scenarios"][case["condition"]] and digest(spec) == result["scenario_sha256"], "scenario identity")
            actions, states = read(folder / "actions.json"), read(folder / "final_state.json")
            need(result["env_steps"] == len(actions) == result["action_count"] and len(actions) <= (500 if case["task"] == "ActiveTrack" else 50), "step count")
            public_success = states[0]["success"]
            if case["task"] == "ActiveTrack":
                public_success = public_success or (states[0]["truncated"] and not states[0]["lost"])
                if result["success"]:
                    need(result["env_steps"] == 500, "ActiveTrack success requires the full survival horizon")
            need(result["success"] == public_success, "backend/public outcome")
            path_length = validate_ecm_actions(actions,spec,case["task"]) if case["task"] in ECM_TASKS else validate_actions(actions,spec,len(states))
            need(math.isclose(path_length/states[0]["world_scale"],result["path_m_total"],abs_tol=1e-12),"path accounting")
            actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
            need(actual==set(result['evidence_sha256'])|{'result.json','process.json','process.log','benchmark_receipt.json'}, 'unbound evidence')
            need(result['schema']=='effect-recovery-benchmark-episode-v1','result schema')
            trace=read(folder/'public_trace.json')
            need(len(trace)==result['primitive_count'],'primitive count')
            effect=result.get('effect_accounting',{})
            effect_events=[]
            effect_path=folder/'effect_control/events.jsonl'
            if effect_path.exists():
                effect_events=[json.loads(line) for line in effect_path.read_text(encoding='utf-8').splitlines()]
            probes=[e for e in effect_events if e['kind']=='effect_probe']
            repairs=[e for e in effect_events if e['kind']=='grounded_regrasp']
            verifications=[e for e in effect_events if e['kind']=='effect_verified']
            need(len(probes)==effect.get('effect_probes',0),'effect probe accounting')
            need(len(repairs)==effect.get('regrasp_attempts',0)<=1,'regrasp accounting')
            need(sum(e['steps'] for e in repairs)==effect.get('regrasp_steps',0)<=10,'regrasp steps')
            from types import SimpleNamespace
            from repro.effect_recovery.control import EffectControl
            for event in probes:
                need(event['missed']==EffectControl.missed_effect(SimpleNamespace(**event['before']),SimpleNamespace(**event['after'])),'effect predicate mismatch')
            for event in repairs:
                previous=[e for e in probes if e['step']<event['step']]
                need(previous and previous[-1]['missed'],'regrasp lacks missing-effect evidence')
                need(0<=event['steps']<=event['available']<=10,'regrasp cap')
                need(event['step']-previous[-1]['step']==event['steps'],'regrasp physical step interval')
            if config['effect_mode'] is None:
                need(not effect and not effect_events,'inapplicable effect middleware ran')
            else:
                need(effect.get('mode')==config['effect_mode'],'effect mode changed')
            if case['task'] in ECM_TASKS or case['task'] in ('NeedleRegrasp','BiPegTransfer'):
                need(not probes and not repairs,'out-of-scope grasp intervention')
            accounting = result["accounting"]
            need(accounting['model_calls']==0 and not accounting['model_records'],'benchmark must remain offline')
            need(bool(accounting["provider_failed"]) == bool(infrastructure), "unclassified provider fault")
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
                need(request["model"] == "gpt-6-astra", "request model")
                need(request["max_tokens"] == 8192 and request["reasoning_effort"] == "high", "model settings")
                if case["method"] == "online":
                    need(not any(CONTRACT_MARKER in m.get("content", "") for m in request["messages"] if isinstance(m.get("content"),str)), "native request received replacement constraints")
                    need("# Cached-program execution" not in (folder / "prompt.txt").read_text(encoding="utf-8"), "native prompt modified for caching")
                else:
                    contracts = [m["content"][len(CONTRACT_MARKER):] for m in request["messages"] if isinstance(m.get("content"),str) and m["content"].startswith(CONTRACT_MARKER)]
                    need(len(contracts) == 1 and json.loads(contracts[0]) == static_contract(), "replacement checker contract missing")
                if record["status"] == "provider_error":
                    need(infrastructure is not None and index == len(model_records), "unreviewed or nonterminal provider error")
                    need(record["http_status"] == infrastructure["http_status"] and record["tokens"] is None, "reviewed response status/usage")
                    need(isinstance(response.get("error"),dict) and not response.get("choices") and response.get("usage") is None,
                         "HTTP error body must not contain a model completion or known usage")
                    continue
                need(response["model"] == "gpt-6-astra", "response model")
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
                values = [record["tokens"][field] if record["tokens"] is not None else None for record in model_records]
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
            if manifest["stage"] == "parity":
                need(case["policy"] == "p0" and config["method"] == "fixed", "native parity cannot contain optimization")
                native_root = ROOT / ("runs/astra-paired-pilot-20261107" if case["source"] == 0 else "runs/astra-paired-200-20261107")
                native_folder = native_root / source["source_cell_id"]
                need(sha((native_folder / "calls.jsonl").read_bytes()) == source["source_evidence_sha256"]["calls.jsonl"], "native ledger evidence changed")
                need(normalized_ledger(folder / "calls.jsonl") == normalized_ledger(native_folder / "calls.jsonl"), "exact native primitive ledger")
                for key in ("initial_scene_sha256","initial_observation_sha256","trajectory_sha256","initial_images"):
                    need(result[key] == source["source_pair_evidence"][key], "native initial condition differs: " + key)
                need(result["success"] == source["source_environment_success"] and result["env_steps"] == source["source_development_cost"]["counts"]["env_steps"], "native outcome/steps")
                parity.append(case["id"])
            rows.append({**case, "success": result["success"], "valid_success": result["success"] and not result["protocol_error"], "runtime_status":result["status"],
                         "infrastructure_fault":infrastructure, "request_usage":usage_parts(model_records),
                         "tracking_quality":tracking_quality(normalized_ledger(folder / "calls.jsonl"),result["env_steps"],500) if case["task"] == "ActiveTrack" else None,
                         "protocol_error":result["protocol_error"],"plan_replacements":replacements,"env_steps": result["env_steps"],
                         "path_m_total": result["path_m_total"], "model_calls": accounting["model_calls"],
                         "local_retries": accounting["local_retries"], "total_tokens": accounting["total_tokens"],
                         "effect_accounting":effect,"missing_effect_alarms":sum(e['missed'] for e in probes),
                         "verified_regrasp_holding":sum(e.get('repaired',False) and e['holding'] for e in verifications),
                         "verified_regrasp_success":sum(e.get('repaired',False) and e['success'] for e in verifications),
                         "process_sha256":sha((folder/'process.json').read_bytes()),
                         "model_wait_s": accounting["model_wait_s"], "process_wall_s": process["wall_s"],
                         "result_path":(folder / "result.json").resolve().relative_to(ROOT).as_posix(),
                         "public_state_queries":sum(e["name"]=="view_env_state" for e in read(folder / "public_trace.json")),
                         "initial_scene_sha256":result["initial_scene_sha256"], "scenario_sha256":result["scenario_sha256"],
                         "result_sha256": sha((folder / "result.json").read_bytes())})
        except Exception as exc:
            errors.append({"id": case["id"], "error": str(exc)})
    for source_path,(_,expected_hash) in source_cache.items():
        need(sha((ROOT/source_path).read_bytes())==expected_hash,'source bundle changed during audit')
    groups = defaultdict(list)
    for row in rows:
        groups[(row["source"], row["policy"])].append(row)
    summary = [{"source": key[0], "policy": key[1], "n": len(group),
                "provider_faults":sum(bool(r["infrastructure_fault"]) for r in group),
                "unknown_policy_endpoints":sum(bool(r["infrastructure_fault"] and r["infrastructure_fault"]["unknown_policy_endpoint"]) for r in group),
                "successes": sum(r["valid_success"] for r in group),"invalid_proposals":sum(bool(r["protocol_error"]) for r in group),"plan_replacements":sum(r["plan_replacements"] for r in group), "model_calls": sum(r["model_calls"] for r in group),
                "local_retries": sum(r["local_retries"] for r in group)} for key, group in sorted(groups.items())]
    faults = [{"id":r["id"], **r["infrastructure_fault"]} for r in rows if r["infrastructure_fault"]]
    return {"schema": "effect-benchmark-audit-v1", "stage":manifest["stage"], "reporter_sha256":sha(Path(__file__).read_bytes()), "implementation":manifest["implementation"], "complete_valid": not errors and not missing and not faults,
            "complete_artifacts": not errors and not missing, "audited":len(rows),
            "infrastructure_faults":faults, "disposition":disposition_evidence,
            "manifest_sha256": manifest["sha256"], "planned": len(manifest["cases"]), "valid": len(rows)-len(faults),
            "errors": errors, "missing": missing, "native_primitive_parity": parity, "summary": summary, "episodes": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--disposition", type=Path)
    args = p.parse_args()
    report = audit(args.root, args.disposition)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
    print(json.dumps({k: report[k] for k in ("complete_valid", "complete_artifacts", "planned", "audited", "valid", "infrastructure_faults", "errors", "native_primitive_parity", "summary")}))
    return 0 if report["complete_artifacts"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
