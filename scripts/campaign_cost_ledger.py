"""Inventory actual campaign attempts once, including failed generations and gates."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATION = "pyrua-surrol-repair-generation-v1"
PHYSICAL = {"pyrua-surrol-adaptive-episode-v1", "pyrua-surrol-cohort-replay-episode-v1", "prefix-counterfactual-v1",
    "deployment-runtime-episode-v1", "pyrua-surrol-efficiency-episode-v1", "guarded-runtime-episode-v1",
    "pyrua-surrol-joint-episode-v1", "autonomous-library-episode-v1", "autonomous-library-contract-episode-v1", "local-recovery-episode-v1",
    "scheduled-runtime-episode-v1", "stress-factorial-episode-v1", "confirmation-runtime-episode-v1"}
FIELDS = ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens")
GENERATION_PLANS = {"efficiency-generation-v1", "feedback-generation-v1", "local-recovery-generation-v1"}


def provider_slots(manifest):
    slots=manifest.get("slots",[])
    if manifest.get("schema")=="efficiency-parameters-v1":
        need(manifest["model_calls"]==0,"deterministic parameters unexpectedly call a provider")
        return []
    if slots:
        need(manifest.get("schema") in GENERATION_PLANS,"unclassified generation-slot manifest")
    return slots


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def totals(rows):
    result = {}
    for field in FIELDS:
        known = [r["tokens"][field] for r in rows if r.get("tokens") is not None and r["tokens"].get(field) is not None]
        result[field] = {"reported_sum": sum(known), "known_records": len(known), "unknown_records": len(rows)-len(known)}
    return result


def add_provider(records, path, record):
    """A nested fresh helper may be discovered both through its episode and directly."""
    key = path.resolve().relative_to(ROOT).as_posix()
    if key in records:
        need(records[key]["record_sha256"] == sha(path), "provider record changed during inventory")
        return
    need(read(path) == record, "provider accounting differs from raw record")
    folder = path.parent
    request = folder / ("request.body.json" if (folder / "request.body.json").exists() else "request.body")
    need(sha(request) == record["request_sha256"], "provider request changed")
    response = folder / "response.body"
    payload = None
    if response.exists():
        need(sha(response) == record["response_sha256"], "provider response changed")
        payload = read(response)
    tokens = record.get("tokens")
    if tokens is not None:
        need(payload is not None and payload.get("model") == "gpt-6-astra", "known usage without model response")
        usage = payload["usage"]
        expected = {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"],
            "total_tokens": usage["total_tokens"], "cached_input_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
            "reasoning_output_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")}
        need(tokens == expected and tokens["input_tokens"] + tokens["output_tokens"] == tokens["total_tokens"], "provider usage mismatch")
    records[key] = {"record": key, "record_sha256": sha(path), "status": record["status"],
        "http_attempts": record.get("http_attempts", 1), "tokens": tokens, "wall_s": record["wall_s"],
        "category": "candidate_or_helper_generation" if record.get("schema") == GENERATION else "runtime_inference"}


def inventory():
    roots = sorted(p for p in (ROOT / "runs").glob("*20261112") if p.is_dir())
    physical, providers, pending, inputs, errors = [], {}, [], [], []
    for root in roots:
        manifest = root / "manifest.json"
        if manifest.exists():
            m = read(manifest)
            inputs.append({"path":manifest.relative_to(ROOT).as_posix(), "sha256":sha(manifest)})
            for case in m.get("cases", []):
                folder = root / case["id"]
                if not (folder / "result.json").exists() or not (folder / "process.json").exists():
                    pending.append(folder.relative_to(ROOT).as_posix())
            for slot in provider_slots(m):
                folder = root / "attempts" / slot["id"]
                if not (folder / "generation/result.json").exists() or not (folder / "process.json").exists():
                    pending.append(folder.relative_to(ROOT).as_posix())
        for path in sorted(root.rglob("result.json")):
            try:
                r = read(path)
                if r.get("schema") == GENERATION:
                    add_provider(providers, path, r)
                    continue
                need(r.get("schema") in PHYSICAL, "unclassified result schema")
                folder = path.parent
                process = read(folder / "process.json") if (folder / "process.json").exists() else None
                physical.append({"result":path.relative_to(ROOT).as_posix(), "sha256":sha(path), "schema":r["schema"],
                    "campaign":root.name, "status":r.get("status"), "error":r.get("error"), "success":r.get("success"),
                    "env_steps":r.get("env_steps"), "episode_wall_s":r.get("total_wall_s"),
                    "process_wall_s":process.get("wall_s") if process else None})
                a = r.get("accounting", {})
                records = a.get("model_records", [])
                need(len(records) == a.get("model_calls", r.get("model_calls", 0)), "unaccounted runtime calls")
                for i, record in enumerate(records, 1):
                    model = folder / "arbitration" / f"model_{i:02d}"
                    record_path = model / ("result.json" if record.get("schema") == GENERATION else "record.json")
                    add_provider(providers, record_path, record)
            except Exception as exc:
                errors.append({"path":path.relative_to(ROOT).as_posix(), "error":str(exc)})
    construction = []
    for source, name in enumerate(("results/offline-source-20261107/fixed-cells-seed0.json",
                                   "results/efficiency-recovery-20261112/sources/native-seed1.json",
                                   "results/efficiency-recovery-20261112/sources/native-seed2.json")):
        path = ROOT / name
        bundle = read(path)
        inputs.append({"path":name, "sha256":sha(path)})
        for task, policy in bundle["policies"].items():
            cost = policy["source_development_cost"]
            construction.append({"source":source, "task":task, "native_cell":policy["source_cell_id"],
                "bundle":name, "tokens":cost["tokens"], "counts":cost["counts"]})
    need(len(construction) == len({(r["source"],r["task"]) for r in construction}) == 30, "complete unique source construction")
    categories = defaultdict(list)
    for row in providers.values():
        categories[row["category"]].append(row)
    costs = {category:{"records":len(group), "http_attempts":sum(r["http_attempts"] for r in group),
                      "model_wait_s":sum(r["wall_s"] for r in group), "tokens":totals(group)}
             for category,group in categories.items()}
    groups = defaultdict(list)
    for row in physical:
        groups[row["campaign"]].append(row)
    campaigns = [{"campaign":name, "physical_attempts":len(group),
                  "known_environment_steps":sum(r["env_steps"] for r in group if r["env_steps"] is not None),
                  "unknown_step_attempts":sum(r["env_steps"] is None for r in group),
                  "sum_process_wall_s":sum(r["process_wall_s"] for r in group if r["process_wall_s"] is not None)}
                 for name,group in sorted(groups.items())]
    return {"schema":"campaign-cost-inventory-v1", "inventory_valid":not errors, "all_declared_cases_terminal":not pending,
        "snapshot_utc":datetime.now(timezone.utc).isoformat(), "ledger_source_sha256":sha(Path(__file__)),
        "errors":errors, "pending":pending, "roots":[p.relative_to(ROOT).as_posix() for p in roots], "inputs":inputs,
        "physical_attempts":len(physical), "physical_campaigns":campaigns, "physical_records":physical,
        "provider_records":list(providers.values()), "provider_summary":costs,
        "source_construction":{"native_episodes":30, "tokens":totals(construction),
            "http_attempts":sum(r["counts"]["http_attempts"] for r in construction), "records":construction},
        "known_total_tokens_including_source_construction":sum(r["tokens"]["total_tokens"] for r in
            [*providers.values(), *construction] if r["tokens"] is not None),
        "cost_usd":None,
        "notes":["Scope: actual run roots ending 20261112 plus the 30 native source-construction episodes, charged once.",
                 "Physical reruns and parity/debug attempts are real costs, even if actions are identical; they are not deduplicated by content.",
                 "Provider records are deduplicated by physical record path; nested fresh-helper records are not charged twice.",
                 "The 219 allocation-policy replays read existing evaluations and add no robot episodes or repeated candidate-construction cost.",
                 "Unknown provider usage is retained as unknown, never zero. Cached input and reasoning output are subsets, not additional tokens.",
                 "Summed process time is resource occupancy across concurrent attempts, not elapsed campaign time or a latency ranking.",
                 "Other first-phase benchmark episodes are outside this optimization-campaign accounting boundary.",
                 "Deterministic parameter slots use zero provider calls; their local AST transformation CPU time was not separately instrumented.",
                 "This inventory complements semantic run audits; it is not an independent certification of task outcomes."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=inventory()
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ("inventory_valid","all_declared_cases_terminal","errors","physical_attempts","provider_summary")}))
    return 0 if report["inventory_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
