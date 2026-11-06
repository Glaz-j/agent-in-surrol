"""Freeze all ten unique, audited paired cells/seed-0 policies, including failures."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

from . import ROOT
from .identity import digest, implementation_identity
from repro.paired.suite import TASKS

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_new(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")


def validate_source_cohort(manifest, audit):
    expected = {(task, 0, interface) for task in TASKS for interface in ("cells", "primitive_tools")}
    plan = manifest["identity"]["planned_cells"]
    actual = [(c["task"], c["seed"], c["interface"]) for c in plan]
    if len(actual) != 20 or set(actual) != expected:
        raise ValueError("source must be the complete fixed ten-task seed-0 paired cohort")
    config = manifest["identity"]["config"]
    for cell in plan:
        expected_budget = config["bimanual_budget_s"] if cell["task"] in ("NeedleRegrasp", "BiPegTransfer") else config["budget_s"]
        if cell["max_episode_steps"] != (500 if cell["task"] == "ActiveTrack" else 50) \
                or cell["budget_s"] != expected_budget \
                or cell["cell_id"] != f"{cell['task']}_s0_{cell['interface']}":
            raise ValueError("source plan contradicts its native horizon, task budget or cell identity")
    if manifest["identity"]["config"]["fake"] or audit["fake"]:
        raise ValueError("fake integration runs cannot become a learned source policy")
    if not audit["complete_valid"] or audit["valid_episodes"] != 20 or audit["verified_pairs"] != 10:
        raise ValueError("source campaign is not independently complete and valid")
    if audit["manifest_sha256"] != manifest["identity_sha256"]:
        raise ValueError("independent audit identifies a different source manifest")
    if digest(manifest["identity"]) != manifest["identity_sha256"]:
        raise ValueError("source manifest identity is invalid")
    rows = audit["episodes"]
    if len(rows) != 20 or {(r["task"], r["seed"], r["interface"]) for r in rows} != expected \
            or any(r["valid"] is not True for r in rows):
        raise ValueError("source audit does not contain the complete valid cohort")


def extract_bundle(source_suite: Path) -> dict:
    """All ten unique seed-0 cells sources, retaining failures unconditionally."""
    from scripts.report_paired_suite import audit
    source_suite = source_suite.resolve()
    manifest = read(source_suite / "manifest.json")
    checked = audit(source_suite)
    validate_source_cohort(manifest, checked)
    identity = implementation_identity()
    if manifest["identity"]["sources"] != identity["paired_sources"] \
            or manifest["identity"]["config"]["runtime_environment"] != identity["environment"]:
        raise ValueError("source evaluator/environment differs from the current replay implementation")
    by_cell = {row["cell_id"]: row for row in checked["episodes"]}
    policies = {}
    for task in TASKS:
        cell_id = f"{task}_s0_cells"
        folder = source_suite / cell_id
        row = by_cell[cell_id]
        snapshots = {}
        for name in ("result.json", "runtime/messages.json"):
            raw = (folder / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != row["evidence_sha256"].get(name):
                raise ValueError("source bytes changed after independent audit: " + cell_id + "/" + name)
            snapshots[name] = json.loads(raw)
        result, messages = snapshots["result.json"], snapshots["runtime/messages.json"]
        responses = [message for message in messages if message.get("role") == "assistant"]
        # No branching on success: failed seed-0 policies are frozen too.
        policies[task] = {"task": task, "source_cell_id": cell_id, "source_seed": 0,
            "source_status": result["status"], "source_environment_success": result["environment_success"],
            "source_evidence_sha256": row["evidence_sha256"], "source_pair_evidence": row["pair_evidence"],
            "source_message_sha256": [digest(message) for message in messages],
            "source_code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in sorted((folder / "workspace").glob("cell_*.py"))},
            "source_development_cost": {"tokens": row["tokens"], "counts": row["counts"], "cost_usd": None},
            "execution": {"feedback": result["protocol"]["feedback"], "images": result["protocol"]["images"],
                          "tool_choice": result["protocol"]["tool_choice"], "nudges": result["protocol"]["nudges"],
                          "max_episode_steps": result["max_episode_steps"],
                          "model_reply_budget": result["protocol"]["model_reply_budget"],
                          "online_budget_s": result["protocol"]["budget_s"]},
            "responses": responses, "response_sequence_sha256": digest(responses)}
    bundle = {"schema": "pyrua-surrol-offline-bundle-v1", "method": "fixed-cells-seed0-response-replay",
        "selection_rule": "all ten sole cells seed-0 attempts, regardless of success; no replacement",
        "source_suite": str(source_suite), "source_manifest": manifest,
        "source_audit": checked, "source_audit_sha256": digest(checked), "implementation": identity,
        "source_status_counts": dict(Counter(policy["source_status"] for policy in policies.values())),
        "source_environment_successes": sum(policy["source_environment_success"] for policy in policies.values()),
        "source_development_cost": {
            "selected_cells": checked["interfaces"]["cells"],
            "full_pilot_by_interface": checked["interfaces"],
            "cost_usd": None, "note": "This covers the source pilot only, not prior schema probes or other development work; source costs are separate from zero evaluation API cost."},
        "policies": policies}
    bundle = {**bundle, "bundle_sha256": digest(bundle)}
    verify(bundle)
    return bundle


def verify(bundle):
    content = {k: v for k, v in bundle.items() if k != "bundle_sha256"}
    if bundle.get("schema") != "pyrua-surrol-offline-bundle-v1" or digest(content) != bundle.get("bundle_sha256"):
        raise ValueError("frozen bundle identity is invalid")
    if digest(bundle.get("source_audit")) != bundle.get("source_audit_sha256"):
        raise ValueError("source audit identity is invalid")
    validate_source_cohort(bundle["source_manifest"], bundle["source_audit"])
    if set(bundle["policies"]) != set(TASKS):
        raise ValueError("frozen bundle must retain all ten tasks")
    manifest = bundle["source_manifest"]
    config = manifest["identity"]["config"]
    rows = {r["cell_id"]: r for r in bundle["source_audit"]["episodes"]}
    cells = {c["cell_id"]: c for c in manifest["identity"]["planned_cells"]}
    for task, policy in bundle["policies"].items():
        if policy["task"] != task or policy["source_seed"] != 0 or policy["source_cell_id"] != f"{task}_s0_cells" \
                or policy["response_sequence_sha256"] != digest(policy["responses"]):
            raise ValueError("source selection or response identity was altered")
        row, cell = rows[policy["source_cell_id"]], cells[policy["source_cell_id"]]
        responses = policy["responses"]
        if len(responses) != row["counts"]["successful_model_replies"] \
                or any(message.get("role") != "assistant" for message in responses):
            raise ValueError("the full audited assistant response sequence must be retained")
        remaining = iter(policy["source_message_sha256"])
        if not all(any(value == digest(message) for value in remaining) for message in responses):
            raise ValueError("frozen responses differ from the source message order")
        if policy["source_status"] != row["status"] or policy["source_environment_success"] is not row["success"] \
                or policy["source_evidence_sha256"] != row["evidence_sha256"] \
                or policy["source_pair_evidence"] != row["pair_evidence"]:
            raise ValueError("policy source outcome/evidence differs from the audited source")
        expected = {"feedback": config["feedback"], "images": config["images"],
                    "tool_choice": config["tool_choice"], "nudges": config["nudges"],
                    "model_reply_budget": config["model_reply_budget"],
                    "max_episode_steps": cell["max_episode_steps"], "online_budget_s": cell["budget_s"]}
        if policy["execution"] != expected:
            raise ValueError("frozen execution conditions differ from the source plan")


def verify_runtime(bundle):
    verify(bundle)
    if bundle["implementation"] != implementation_identity():
        raise ValueError("replay source/environment/prototype identity drifted")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("refusing to replace an existing frozen bundle")
    if args.out.resolve() == args.suite.resolve() or args.suite.resolve() in args.out.resolve().parents:
        parser.error("frozen bundle output must be outside the read-only source suite")
    bundle = extract_bundle(args.suite)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_new(args.out, bundle)
    print(json.dumps({"bundle_sha256": bundle["bundle_sha256"], "policies": len(bundle["policies"]),
                      "source_status_counts": bundle["source_status_counts"]}))

if __name__ == "__main__":
    main()
