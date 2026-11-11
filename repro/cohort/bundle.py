"""Freeze predeclared source seeds from the complete native 200-episode study.

This schema never rewrites the original seed-zero bundle or its validator.
Every selected task is retained, regardless of success. Source generation seeds
are provenance, not independent evaluation seeds or repeated identical prompts.
"""
import argparse
import hashlib
import json
from pathlib import Path

import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest, implementation_identity
from repro.paired.suite import TASKS, INTERFACES

SCHEMA = "pyrua-surrol-source-cohort-v1"
DECLARED_SEEDS = (1, 2)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def validate_cohort(manifest, audit):
    expected = {(task, seed, interface) for task in TASKS for seed in range(10)
                for interface in INTERFACES}
    identity = manifest["identity"]
    plan = identity["planned_cells"]
    need(len(plan) == 200 and {(c["task"], c["seed"], c["interface"]) for c in plan} == expected,
         "complete 200-episode native source cohort required")
    need(digest(identity) == manifest["identity_sha256"] == audit["manifest_sha256"],
         "source manifest identity differs")
    need(not identity["config"]["fake"] and not audit["fake"], "real sources required")
    need(audit["complete_valid"] and audit["valid_episodes"] == 200 and audit["verified_pairs"] == 100,
         "complete independent source audit required")
    rows = audit["episodes"]
    need(len(rows) == 200 and {(r["task"], r["seed"], r["interface"]) for r in rows} == expected
         and all(r["valid"] is True for r in rows), "source audit coverage differs")
    for cell in plan:
        need(cell["cell_id"] == f"{cell['task']}_s{cell['seed']}_{cell['interface']}", "source cell identity")
        need(cell["max_episode_steps"] == (500 if cell["task"] == "ActiveTrack" else 50), "native horizon")


def verify(bundle):
    need(bundle.get("schema") == SCHEMA, "source schema")
    need(digest({k:v for k,v in bundle.items() if k != "bundle_sha256"}) == bundle.get("bundle_sha256"),
         "source bundle digest")
    seed = bundle["source_seed"]
    need(type(seed) is int and seed in DECLARED_SEEDS, "source seed must follow declared selection")
    manifest, audit = bundle["source_manifest"], bundle["source_audit"]
    validate_cohort(manifest, audit)
    need(digest(audit) == bundle["source_audit_sha256"], "source audit digest")
    need(set(bundle["policies"]) == set(TASKS), "all ten source policies required, including failures")
    rows = {r["cell_id"]:r for r in audit["episodes"]}
    plan = {c["cell_id"]:c for c in manifest["identity"]["planned_cells"]}
    config = manifest["identity"]["config"]
    for task, policy in bundle["policies"].items():
        name = f"{task}_s{seed}_cells"
        row, cell = rows[name], plan[name]
        need(policy["task"] == task and policy["source_seed"] == seed and policy["source_cell_id"] == name,
             "source task/seed selection")
        responses = policy["responses"]
        need(policy["response_sequence_sha256"] == digest(responses), "response sequence digest")
        raw_messages = policy["source_messages_json"].encode("utf-8")
        need(hashlib.sha256(raw_messages).hexdigest() == row["evidence_sha256"]["runtime/messages.json"],
             "source transcript bytes differ from independent audit")
        messages = json.loads(raw_messages)
        need(responses == [m for m in messages if m.get("role") == "assistant"],
             "complete ordered assistant sequence required")
        need(len(responses) == row["counts"]["successful_model_replies"], "assistant reply count")
        need(policy["source_status"] == row["status"] and policy["source_environment_success"] is row["success"],
             "source outcome cannot be filtered or rewritten")
        need(policy["source_evidence_sha256"] == row["evidence_sha256"]
             and policy["source_pair_evidence"] == row["pair_evidence"], "source evidence differs")
        need(policy["source_development_cost"] == {"tokens":row["tokens"], "counts":row["counts"], "cost_usd":None},
             "source cost differs")
        expected = {key:config[key] for key in ("feedback", "images", "tool_choice", "nudges", "model_reply_budget")}
        expected.update(max_episode_steps=cell["max_episode_steps"], online_budget_s=cell["budget_s"])
        need(policy["execution"] == expected, "source execution conditions differ")
    need(bundle["implementation"]["paired_sources"] == manifest["identity"]["sources"] and
         bundle["implementation"]["environment"] == config["runtime_environment"], "native source implementation differs")


def verify_runtime(bundle):
    verify(bundle)
    need(bundle["implementation"] == implementation_identity(), "source/native runtime drift")


def extract(root, audit_path, seed):
    root = Path(root).resolve()
    manifest, audit = read(root / "manifest.json"), read(audit_path)
    validate_cohort(manifest, audit)
    need(seed in DECLARED_SEEDS, "undeclared source seed")
    policies = {}
    for row in audit["episodes"]:
        if row["seed"] != seed or row["interface"] != "cells":
            continue
        folder = root / row["cell_id"]
        # The re-audit checks all source files. Recheck every selected evidence
        # byte here so a stale report cannot certify a changed source policy.
        for relative, expected_hash in row["evidence_sha256"].items():
            need(hashlib.sha256((folder / relative).read_bytes()).hexdigest() == expected_hash,
                 "selected source changed after audit: " + row["cell_id"] + "/" + relative)
        result = read(folder / "result.json")
        raw_messages = (folder / "runtime/messages.json").read_bytes()
        messages = json.loads(raw_messages)
        responses = [m for m in messages if m.get("role") == "assistant"]
        policy = {"task":row["task"], "source_seed":seed, "source_cell_id":row["cell_id"],
                  "source_status":row["status"], "source_environment_success":row["success"],
                  "source_evidence_sha256":row["evidence_sha256"], "source_pair_evidence":row["pair_evidence"],
                  "source_messages_json":raw_messages.decode("utf-8"), "responses":responses, "response_sequence_sha256":digest(responses),
                  "source_development_cost":{"tokens":row["tokens"], "counts":row["counts"], "cost_usd":None},
                  "execution":{key:result["protocol"][key] for key in
                               ("feedback", "images", "tool_choice", "nudges", "model_reply_budget")}}
        policy["execution"].update(max_episode_steps=result["max_episode_steps"], online_budget_s=result["protocol"]["budget_s"])
        policies[row["task"]] = policy
    bundle = {"schema":SCHEMA, "source_seed":seed, "selection_rule":
              "All ten cells programs from source seeds 1 and 2; no outcome-conditioned replacement. Seed-zero source remains separate.",
              "source_suite":str(root), "source_manifest":manifest, "source_audit":audit,
              "source_audit_sha256":digest(audit), "implementation":implementation_identity(), "policies":policies,
              "cost_note":"Each source episode is charged once across reuse experiments; full 200-episode original study costs remain separately available."}
    bundle["bundle_sha256"] = digest(bundle)
    verify_runtime(bundle)
    return bundle


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--audit", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, choices=DECLARED_SEEDS, required=True)
    args = p.parse_args()
    bundle = extract(args.root, args.audit, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_new(args.out, bundle)
    print({"source_seed":args.seed, "policies":len(bundle["policies"]), "bundle_sha256":bundle["bundle_sha256"]})


if __name__ == "__main__":
    main()
