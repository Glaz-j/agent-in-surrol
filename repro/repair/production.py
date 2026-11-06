"""Bind real archived evidence to the development-only repair state machine.

The default command only prepares a plan: no model request or simulation runs.
Execution requires an existing immutable plan and an explicit --run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from . import ROOT
from . import audit, feedback, prompts, selection, suite
from .identity import digest, implementation_identity
from repro.offline.bundle import verify_runtime
from repro.offline.report import audit as audit_offline

BUNDLE = "results/offline-source-20261107/fixed-cells-seed0.json"
BUNDLE_SHA256 = "2b2661b7cb750cfd1d7b82ab6d4084c9b3f67d1c0cf291ff002aafedb06811e8"
SOURCE = "runs/astra-paired-pilot-20261107"
COHORTS = (("original_source0", "offline-fixed-source0-20261107"),
           ("original_dev1_9", "offline-fixed-dev1-9-20261107"),
           ("original_headroom10_39", "offline-headroom-dev10-39-20261107"))
CONFIRMATION = "runs/offline-failure-confirmation-20261107/confirmation-plan.json"
CONFIRMATION_SHA256 = "c869ab903e5537c85b6a300e23a174599e118fd2b08b56f773cdb0daf4be6539"


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def case_id(task, seed):
    """Host-only stable opaque label; the prompt projector never sees it."""
    return "case_" + digest({"namespace": "repair-dev-v2", "task": task, "seed": seed})[:24]


def feedback_loader(row, identity):
    need(row.get("valid") is True, "feedback needs independently audited evidence")
    outcome = {"audited": True, "environment_success": row["environment_success"],
               "status": row["native_status"], "env_steps": row["env_steps"],
               "max_episode_steps": 50, "finish_status": row["finish_status"]}
    value = feedback.load_public_feedback(row["artifact_ref"], identity, outcome)
    # The parser rereads only public files, but these must still be the bytes
    # the independent auditor inspected. Do not accept a valid=True shortcut.
    for short, relative in (("messages", "native_replay/messages.json"), ("calls", "calls.jsonl")):
        need(value["source_hashes"][short] == row["evidence_sha256"][relative],
             "public feedback changed after independent audit")
    return value


def bootstrap_expected(case, bundle, implementation):
    source = bundle["policies"][case["task"]]
    return {**suite.cache_key(case), "kind": "bootstrap", "initial": case["initial"],
        "source_bundle_sha256": bundle["bundle_sha256"], "source_policy": source,
        "source_protocol_kind": "offline", "implementation": implementation,
        "implementation_sha256": digest(implementation), "candidate": None, "ancestors": [],
        "max_episode_steps": 50, "offline_budget_s": 120, "eligible_ref": case}


def audit_bootstrap(bundle, implementation):
    """Reaudit all eligible original attempts; never substitute repeat runs."""
    cases, rows, provenance = [], {}, []
    environment = digest(implementation["frozen_dependencies"])
    for cohort, name in COHORTS:
        run = Path("runs") / name
        archived_report = Path("results") / name / "report.json"
        checked = audit_offline(run)
        need(checked == read(archived_report), "historical independent report no longer reproduces: " + name)
        need(checked["complete_valid"] and checked["bundle_sha256"] == bundle["bundle_sha256"],
             "incomplete or foreign bootstrap cohort")
        need((run / "source_bundle.json").read_bytes() == (ROOT / BUNDLE).read_bytes(),
             "bootstrap used a different source bundle")
        provenance.append({"cohort": cohort, "run": run.as_posix(), "report": archived_report.as_posix(),
                           "report_sha256": sha(archived_report.read_bytes()),
                           "manifest_sha256": checked["manifest_sha256"]})
        for old in checked["episodes"]:
            if old["task"] not in suite.TASKS:
                continue
            task, seed = old["task"], old["seed"]
            source = bundle["policies"][task]
            folder = run / old["cell_id"]
            case = {"task": task, "seed": seed, "rank": seed, "case_id": case_id(task, seed),
                "cohort": cohort, "artifact_ref": folder.as_posix(), "policy_sha256": digest(source),
                "environment_identity": environment,
                "observation_identity": digest({k: source["execution"][k]
                    for k in ("feedback", "images", "tool_choice", "nudges")}),
                "initial": old["initial_evidence"], "initial_identity": digest(old["initial_evidence"]),
                "eligible_row": old, "eligible_row_sha256": digest(old),
                "execution": read(folder / "execution.json"), "process": read(folder / "process.json")}
            checked_row = audit.audit_episode(folder.as_posix(), bootstrap_expected(case, bundle, implementation))
            need(checked_row["valid"] is True, "bootstrap audit failed: " + str(checked_row["errors"]))
            case["artifact_sha256"] = checked_row["artifact_sha256"]
            cases.append(case)
            rows[case["case_id"]] = checked_row
    cases.sort(key=lambda case: (suite.TASKS.index(case["task"]), case["rank"]))
    need(len(cases) == 120 and {(c["task"], c["seed"]) for c in cases}
         == {(task, seed) for task in suite.TASKS for seed in range(40)}, "inexact bootstrap bank")
    return cases, rows, provenance


def normalized_ledger(path):
    return [{k: v for k, v in json.loads(line).items() if k not in ("started_at", "elapsed_s")}
            for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def audit_confirmation(bundle, cases, rows):
    """Read and independently check the three predeclared extra attempts."""
    raw = Path(CONFIRMATION).read_bytes()
    need(sha(raw) == CONFIRMATION_SHA256, "failure-confirmation plan changed")
    plan = json.loads(raw)
    need(plan["source_bundle_sha256"] == bundle["bundle_sha256"], "confirmation source differs")
    failures = [case for case in cases if rows[case["case_id"]]["environment_success"] is False]
    selected = failures[:3]
    need(len(selected) == 3 and [(c["task"], c["seed"]) for c in plan["cells"]]
         == [(c["task"], c["seed"]) for c in selected], "failure confirmation selected different cases")
    verified = []
    for planned, original in zip(plan["cells"], selected):
        need(planned["original_episode"] == original["artifact_ref"], "confirmation replaced original attempt")
        checked = audit_offline(Path(planned["out"]))
        need(checked["complete_valid"] and checked["valid_episodes"] == 1
             and checked["manifest_sha256"] == planned["manifest_sha256"], "invalid confirmation audit")
        repeat = checked["episodes"][0]
        folder = Path(planned["out"]) / repeat["cell_id"]
        need(repeat["task"] == original["task"] and repeat["seed"] == original["seed"]
             and repeat["success"] is False and repeat["initial_evidence"] == original["initial"],
             "failure or initial state did not reproduce")
        need(sha((Path(original["artifact_ref"]) / "result.json").read_bytes()) == planned["original_result_sha256"],
             "original result differs from preconfirmation plan")
        need(normalized_ledger(Path(original["artifact_ref"]) / "calls.jsonl")
             == normalized_ledger(folder / "calls.jsonl"), "failure ledger did not reproduce")
        verified.append({"case_id": original["case_id"], "task": original["task"], "seed": original["seed"],
                         "artifact_ref": folder.as_posix(), "independent_audit": checked,
                         "env_steps": repeat["env_steps"]})
    return {"complete_valid": True, "verified_cases": 3, "case_ids": [c["case_id"] for c in selected],
            "plan_ref": CONFIRMATION, "plan_sha256": sha(raw), "cases": verified,
            "additional_environment_steps": sum(v["env_steps"] for v in verified),
            "additional_model_calls": 0, "additional_tokens": 0, "not_in_original_bank_denominator": True}


def prepare(protocol_bytes):
    """Only filesystem reads, Python package inventory and public-log parsing."""
    bundle_bytes = Path(BUNDLE).read_bytes()
    bundle = json.loads(bundle_bytes)
    need(bundle["bundle_sha256"] == BUNDLE_SHA256, "unexpected frozen source bundle")
    verify_runtime(bundle)
    implementation = implementation_identity()
    cases, rows, provenance = audit_bootstrap(bundle, implementation)
    confirmation = audit_confirmation(bundle, cases, rows)
    banks, contexts, all_feedback = {}, {}, {}
    for task in suite.TASKS:
        entries = []
        for case in (c for c in cases if c["task"] == task):
            row = rows[case["case_id"]]
            identity = {k: row[k] for k in ("task", "policy_sha256", "case_id", "environment_identity", "initial_identity")}
            value = feedback_loader(row, identity)
            all_feedback[case["case_id"]] = value
            feature = feedback.initial_features(value, source_bundle_sha256=bundle["bundle_sha256"],
                                                paid_artifact_sha256=row["artifact_sha256"])
            entries.append({"case_id": case["case_id"], "rank": case["rank"],
                            "initial_identity": case["initial_identity"], "features": feature})
        banks[task] = selection.freeze_bank(task, digest(implementation["frozen_dependencies"]),
                                           digest(bundle["policies"][task]), bundle["bundle_sha256"], entries)
        contexts[task] = prompts.load_task_context(bundle, task, Path(SOURCE))
    components = {name: sha((ROOT / "repro" / "repair" / (name + ".py")).read_bytes())
                  for name in ("prompts", "feedback", "selection", "audit", "production", "suite")}
    manifest = suite.make_manifest(bundle_bytes, cases, banks, selection.freeze_permutations(),
                                  implementation, protocol_bytes, components, fake=False,
                                  task_contexts=contexts, confirmation=confirmation)
    # Include the historical report provenance in the immutable identity, too.
    manifest["identity"]["bootstrap_report_provenance"] = provenance
    manifest["identity_sha256"] = digest(manifest["identity"])
    need(implementation_identity() == implementation, "source changed during preparation")
    return manifest, bundle_bytes, rows, all_feedback


def real_hooks():
    return suite.Hooks(select=selection.select, feedback_loader=feedback_loader,
        feedback_builder=selection.build_feedback_package, prompt_builder=prompts.build_prompt,
        generate=suite.run_spec, evaluate=suite.run_spec, audit_generation=audit.audit_generation,
        audit_episode=audit.audit_episode)


def freeze_plan(out, manifest, bundle_bytes, protocol_bytes):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite.suite_lock(out):
        need(not any(path.name != ".suite.lock" for path in out.iterdir()), "refusing to overwrite a plan")
        suite._write(out / "manifest.json", manifest)
        suite._freeze_bytes(out / "source_bundle.json", bundle_bytes)
        suite._freeze_bytes(out / "protocol.txt", protocol_bytes)
        suite._write(out / "implementation.json", manifest["identity"]["implementation"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--protocol", type=Path)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args(argv)
    os.chdir(ROOT)
    out = args.out.resolve()
    if args.run:
        need(args.protocol is None, "execution uses only the frozen protocol.txt")
        manifest = read(out / "manifest.json")
        need(manifest["experiment_kind"] == "development_repair" and manifest["identity"]["config"]["fake"] is False,
             "production execution needs a production manifest")
        need(os.environ.get(manifest["identity"]["config"]["credential_env"]), "generation credential is missing")
        result = suite.run_campaign(out, manifest, (out / "source_bundle.json").read_bytes(),
                                    (out / "protocol.txt").read_bytes(), real_hooks(), resume=True)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["complete"] else 2
    need(args.protocol is not None, "plan preparation requires --protocol")
    protocol_bytes = args.protocol.read_bytes()
    manifest, bundle_bytes, rows, _ = prepare(protocol_bytes)
    freeze_plan(out, manifest, bundle_bytes, protocol_bytes)
    print(json.dumps({"plan_only": True, "manifest_sha256": manifest["identity_sha256"],
                      "bootstrap_cases": len(rows), "bootstrap_successes": sum(r["environment_success"] for r in rows.values()),
                      "verified_failure_confirmations": manifest["identity"]["confirmation"]["verified_cases"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
