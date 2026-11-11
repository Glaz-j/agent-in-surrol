"""Audit autonomous helper selection, bounded execution, raw usage and parity."""
import argparse
import ast
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from scripts.report_deployment_suite import read, sha, digest, need
from scripts.report_stress_suite import validate_actions
from repro.library_runtime.program import configuration, bank_entry, TASKS
from repro.cohort.bundle import verify as verify_source
from repro.guarded.blocks import segment
from repro.recovery.contract import helper_code
from repro.repair.generation import validate_request, _usage, _parse_candidate
from repro.library_contract_runtime.transport import static_contract


def validate_helper_invocation(code, definition, ctx):
    prefix = definition + "\n"
    need(code.startswith(prefix), "helper definition differs")
    tree = ast.parse(code[len(prefix):])
    need(len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr), "helper invocation statements")
    call = tree.body[0].value
    need(isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "recover"
         and len(call.args) == 1 and not call.keywords, "helper invocation shape")
    # Public dataclasses contain tuples; JSON evidence represents them as arrays.
    # Compare the literal's canonical JSON value, not its Python repr spelling.
    need(json.loads(json.dumps(ast.literal_eval(call.args[0]))) == ctx, "helper context differs")


def audit(root):
    root = Path(root)
    manifest = read(root / "manifest.json")
    need(manifest["sha256"] == digest({k:v for k,v in manifest.items() if k != "sha256"}), "manifest identity")
    parity = manifest["stage"] == "parity"
    sources, policies, conditions = ((1,), ("p0", "handwritten"), ("clean",)) if parity else (
        (1, 2), ("handwritten", "library_r0", "library_r1", "fresh"), ("position6", "attenuation_long", "attenuation_strong"))
    explicit_contract = manifest["schema"] == "autonomous-library-contract-suite-v1"
    if explicit_contract and not parity:
        policies = ("fresh",)
    expected = {(s,t,3,c,a) for s in sources for t in TASKS for c in conditions for a in policies}
    need(len(manifest["cases"]) == len(expected) and {
        (c["source"],c["task"],c["seed"],c["condition"],c["policy"]) for c in manifest["cases"]} == expected, "declared full matrix")
    rows, errors, missing = [], [], []
    for case in manifest["cases"]:
        folder = root / case["id"]
        if not all((folder / n).exists() for n in ("result.json", "process.json")):
            missing.append(case["id"])
            continue
        try:
            r, process = read(folder / "result.json"), read(folder / "process.json")
            need(process["exit_code"] == 0 and not process["timed_out"], "process failure")
            need(r["error"] is None and r["status"] == "completed", "runtime failure")
            need(all(r[k] == case[k] for k in ("task", "seed", "condition", "policy")), "case differs")
            config = configuration(case["task"],case["policy"])
            need(r["configuration"] == case["configuration"] == config, "configuration differs")
            need(r["split"] == manifest["stage"] and r["source_seed"] == case["source"], "split/source")
            need(r["implementation_sha256"] == digest(manifest["implementation"]) and read(folder / "implementation.json") == manifest["implementation"], "runtime identity")
            bundle = read(ROOT / case["bundle_path"])
            verify_source(bundle)
            need(bundle["implementation"] == manifest["implementation"]["deployment"]["cohort"]["native"], "source/native runtime identity")
            source = bundle["policies"][case["task"]]
            need(r["source_bundle_sha256"] == case["bundle_sha256"] == bundle["bundle_sha256"], "source bundle")
            need(r["source_policy_sha256"] == digest(source), "source policy")
            responses, mapping = segment(source["responses"],config["blocks"])
            need(read(folder / "blocks.json") == {"responses": responses, "mapping": mapping}, "unmodified source segmentation")
            need(r["parameterized_calls"] == 0, "unexpected parameter optimization")
            need({"actions.json", "public_trace.json", "final_state.json", "tool_turns.json"} <= set(r["evidence_sha256"]), "missing evidence")
            for name, checksum in r["evidence_sha256"].items():
                path = (folder / name).resolve()
                need(path.is_relative_to(folder.resolve()) and sha(path.read_bytes()) == checksum, "evidence changed: " + name)
            actions, states, trace = (read(folder / n) for n in ("actions.json", "final_state.json", "public_trace.json"))
            spec = read(folder / "scenario.json")
            need(spec == manifest["scenarios"][case["condition"]] and digest(spec) == r["scenario_sha256"], "scenario identity")
            need(r["env_steps"] == r["action_count"] == len(actions) <= 50 and r["success"] == states[0]["success"], "backend outcome/count")
            distance = validate_actions(actions, spec, len(states)) / states[0]["world_scale"]
            need(math.isclose(distance, r["path_m_total"], abs_tol=1e-12), "path accounting")
            a = r["accounting"]
            need(not a["provider_failed"], "provider failure requires inspection")
            need(len(a["model_records"]) == a["model_calls"] <= config["model_call_cap"], "call budget")
            for index, record in enumerate(a["model_records"], 1):
                model = folder / "arbitration" / f"model_{index:02d}"
                need(read(model / "result.json") == record, "generation record changed")
                raw = (model / "request.body.json").read_bytes()
                validate_request(raw)
                if explicit_contract:
                    marker = "The helper must satisfy the same static contract supplied when generating the reusable library:\n"
                    messages = json.loads(raw)["messages"]
                    contracts = [m["content"][len(marker):] for m in messages if isinstance(m.get("content"),str) and m["content"].startswith(marker)]
                    need(len(contracts) == 1 and json.loads(contracts[0]) == static_contract(), "explicit static contract missing or changed")
                need(sha(raw) == record["request_sha256"], "request hash")
                reply = (model / "response.body").read_bytes()
                need(sha(reply) == record["response_sha256"], "response hash")
                payload = json.loads(reply)
                need(payload["model"] == "gpt-6-astra" and _usage(payload) == record["tokens"], "model/usage")
                context = {"task":case["task"], "source_bundle_sha256":bundle["bundle_sha256"], "parent_policy_sha256":digest(source)}
                need(digest(context) == record["context_sha256"] and record["http_attempts"] == 1 and record["automatic_retries"] == 0, "context/attempt count")
                try:
                    _, candidate = _parse_candidate(payload, context)
                except (ValueError,TypeError,SyntaxError,KeyError):
                    need(record["status"] == "invalid_candidate" and r["protocol_error"], "unclassified invalid candidate")
                else:
                    need(record["status"] == "valid_candidate" and read(model / "candidate.json") == candidate, "candidate differs from provider")
            for field in ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens"):
                values = [m["tokens"][field] for m in a["model_records"]]
                need(a[field] == (sum(values) if all(v is not None for v in values) else None), "aggregate usage")
            decisions = [json.loads(x) for x in (folder / "arbitration/decisions.jsonl").read_text().splitlines()]
            retries = [d for d in decisions if d["action"] == "local_retry"]
            need(len(a["helper_executions"]) == len(retries) == a["local_retries"] <= 2, "helper count")
            entry = bank_entry(case["task"],case["policy"])
            if entry:
                need(read(folder / "arbitration/library_entry.json") == entry == manifest["banks"][f'{case["task"]}/{case["policy"]}'], "helper retrieval identity")
            for i, (h,d) in enumerate(zip(a["helper_executions"], retries), 1):
                need(read(folder / "arbitration" / f"helper_{i:02d}.json") == h, "helper record")
                need(d["assessment"]["alarm"] and d["code"] == h["code"] and d["cached_index"] == h["cached_index"], "helper not triggered by live alarm")
                need(0 <= h["start_step"] <= h["stop_step"] <= len(actions), "helper step interval")
                need(h["physical_steps"] == h["stop_step"]-h["start_step"] <= h["maximum"] <= 6, "helper physical budget")
                need(0 <= h["trace_start"] <= h["trace_stop"] <= len(trace), "helper trace interval")
                need(h["maximum"] == max(0,min(6,h["ctx"]["states"][0]["steps_left"]-2)), "remaining-budget reserve")
                if h["step_limit_exceeded"]:
                    need(r["protocol_error"] == "RecoveryStepLimit", "step violation not classified")
                if case["policy"] in ("library_r0", "library_r1", "fresh"):
                    candidate = entry["candidate"] if entry else read(folder / "arbitration" / h["generation_ref"] / "candidate.json")
                    validate_helper_invocation(h["code"], helper_code(candidate), h["ctx"])
            if parity:
                arm = "p0" if case["policy"] == "p0" else "recover"
                reference = ROOT / "runs/deployment-normal-r1-v1-20261112" / f'{case["task"]}_r1_s3_clean_{arm}'
                original = read(reference / "result.json")
                need(actions == read(reference / "actions.json"), "exact action parity")
                for field in ("initial_scene_sha256", "initial_observation_sha256", "success", "env_steps"):
                    need(r[field] == original[field], "parity differs: " + field)
            rows.append({**case, "success": r["success"], "valid_success": r["success"] and not r["protocol_error"],
                "protocol_error": r["protocol_error"], "env_steps": r["env_steps"], "path_m_total": r["path_m_total"],
                "model_calls": a["model_calls"], "total_tokens": a["total_tokens"], "local_retries": a["local_retries"],
                "helper_steps": sum(h["physical_steps"] for h in a["helper_executions"]),
                "python_failed_turns": sum(t.get("ok") is False for t in read(folder / "tool_turns.json")),
                "result_path": (folder / "result.json").resolve().relative_to(ROOT).as_posix(), "result_sha256": sha((folder / "result.json").read_bytes())})
        except Exception as exc:
            errors.append({"id":case["id"], "error":str(exc)})
    groups = defaultdict(list)
    for row in rows:
        groups[(row["source"], row["policy"])].append(row)
    summary = [{"source":k[0], "policy":k[1], "n":len(v), "successes":sum(r["valid_success"] for r in v),
                **{f:sum(r[f] for r in v) for f in ("model_calls", "total_tokens", "local_retries", "helper_steps")}}
               for k,v in sorted(groups.items())]
    return {"schema":"autonomous-library-audit-v1", "complete_valid":not errors and not missing,
            "stage":manifest["stage"], "implementation":manifest["implementation"], "manifest_sha256":manifest["sha256"],
            "planned":len(manifest["cases"]), "valid":len(rows), "errors":errors, "missing":missing, "summary":summary, "episodes":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args=p.parse_args()
    report=audit(args.root)
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ("complete_valid","planned","valid","errors","summary")}))
    return 0 if report["complete_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
