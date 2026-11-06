"""Frozen v2 public-feedback selection; no model, environment or policy runner.

Selection takes only an already paid history snapshot, before the new candidate
exists. The scheduler must persist this artifact before collecting parent
feedback or generating a candidate. Hashes alone cannot prove external chronology.
"""
from __future__ import annotations

from collections import Counter
import copy
import json
import math
from pathlib import Path
import platform
import random
import re

from .feedback import (PSM_TASKS, SIGNATURE_KINDS, public_event, trace_window, verify_feedback)
from .identity import digest

METHODS = ("B2", "B3", "B4", "C1", "A1")
VERSION = "repair-selection-v2"
MAX_CASE_CHARACTERS = 4000
_SHA = re.compile(r"[0-9a-f]{64}\Z")


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _hash(value):
    return type(value) is str and _SHA.fullmatch(value) is not None


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _verify_hash(value, key):
    _need(type(value) is dict and value.get(key) == digest({k: v for k, v in value.items() if k != key}),
          key + " mismatch")


def _verify_features(feature, task, case, environment, source_policy, source_bundle):
    if feature is None:
        return
    _verify_hash(feature, "features_sha256")
    _need(feature.get("schema") == "repair-public-initial-features-v2", "invalid feature schema")
    expected = {"task": task, "case_id": case["case_id"], "environment_identity": environment,
                "initial_identity": case["initial_identity"], "source_policy_sha256": source_policy,
                "source_bundle_sha256": source_bundle}
    _need(all(feature.get(key) == value for key, value in expected.items()), "features do not identify the paid B0 case")
    _need(_hash(feature.get("paid_artifact_sha256")) and _hash(feature.get("feedback_sha256")), "missing paid feature provenance")
    blocks = feature.get("blocks")
    expected_names = {f"arm{arm}:{point}:{axis}" for arm in range(1 if task == "PegTransfer" else 2)
                      for point in ("grasp_point", "place_point") for axis in range(3)}
    expected_names |= {f"arm{arm}:object_yaw" for arm in range(1 if task == "PegTransfer" else 2)}
    _need(type(blocks) is dict and set(blocks) == expected_names, "unreviewed feature block set")
    for name, block in blocks.items():
        if block is None:
            continue
        _need(type(block) is dict and set(block) == {"kind", "value"}, "invalid feature block")
        if name.endswith("object_yaw"):
            value = block["value"]
            _need(block["kind"] == "circular" and type(value) is list and len(value) == 2
                  and all(type(v) in (int, float) and math.isfinite(v) for v in value)
                  and abs(sum(v * v for v in value) - 1) <= 1e-9, "invalid periodic feature")
        else:
            value = block["value"]
            _need(block["kind"] == "linear" and type(value) in (int, float)
                  and math.isfinite(value) and -1 <= value <= 1, "invalid normalized feature")


def freeze_bank(task, environment_identity, source_policy_sha256, source_bundle_sha256, cases):
    """Freeze 40 opaque cases; source initial features never borrow newer results."""
    _need(task in PSM_TASKS and all(_hash(v) for v in (environment_identity, source_policy_sha256, source_bundle_sha256)),
          "invalid bank identity")
    _need(type(cases) is list and len(cases) == 40, "v2 bank must contain exactly 40 cases")
    ids, ranks = set(), set()
    for case in cases:
        _need(type(case) is dict and set(case) == {"case_id", "rank", "initial_identity", "features"}, "invalid bank case fields")
        _need(type(case["case_id"]) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,127}", case["case_id"]), "invalid opaque case ID")
        _need(type(case["rank"]) is int and 0 <= case["rank"] < 40 and _hash(case["initial_identity"]), "invalid rank/initial identity")
        _need(case["case_id"] not in ids and case["rank"] not in ranks, "duplicate bank identity/rank")
        ids.add(case["case_id"])
        ranks.add(case["rank"])
        _verify_features(case["features"], task, case, environment_identity, source_policy_sha256, source_bundle_sha256)
    bank = {"schema": "repair-public-bank-v2", "task": task, "environment_identity": environment_identity,
        "source_policy_sha256": source_policy_sha256, "source_bundle_sha256": source_bundle_sha256,
        "cases": sorted(copy.deepcopy(cases), key=lambda case: case["rank"])}
    bank["bank_sha256"] = digest(bank)
    return bank


def verify_bank(bank):
    _verify_hash(bank, "bank_sha256")
    expected = freeze_bank(bank["task"], bank["environment_identity"], bank["source_policy_sha256"],
                           bank["source_bundle_sha256"], bank["cases"])
    _need(bank == expected, "bank is not canonical v2")


def freeze_permutations():
    """Only the preregistered single replicate/two rounds; persist before calls."""
    permutations = {}
    for task_index, task in enumerate(PSM_TASKS):
        for round_index in range(2):
            values = list(range(40))
            seed = 20261107 + 100 * task_index + round_index
            random.Random(seed).shuffle(values)
            permutations[f"{task}:{round_index}"] = {"prng_seed": seed, "ranks": values}
    result = {"schema": "repair-probe-permutations-v2", "python_version": platform.python_version(),
              "replicate": 0, "permutations": permutations}
    result["permutations_sha256"] = digest(result)
    return result


def verify_permutations(value):
    _verify_hash(value, "permutations_sha256")
    _need(value.get("schema") == "repair-probe-permutations-v2" and value.get("replicate") == 0, "unsupported permutations")
    _need(value == freeze_permutations(), "permutation algorithm/environment differs from frozen v2")


def feature_distance(first, second):
    """Returns quantized mean block distance and coverage; missing is not zero."""
    if first is None or second is None:
        return {"distance": None, "common_blocks": 0}
    distances = []
    for key in sorted(set(first["blocks"]) & set(second["blocks"])):
        a, b = first["blocks"][key], second["blocks"][key]
        if a is None or b is None or a["kind"] != b["kind"]:
            continue
        if a["kind"] == "linear":
            distances.append((a["value"] - b["value"]) ** 2 / 4)
        else:
            dot = sum(x * y for x, y in zip(a["value"], b["value"]))
            distances.append(max(0.0, min(1.0, (1 - dot) / 2)))
    count = len(distances)
    return {"distance": round(sum(distances) / count, 12) if count >= 3 else None, "common_blocks": count}


def _signature(feedback):
    signature = feedback["summary"]["primary_signature"]
    _need(type(signature) is dict and set(signature) == {"kind", "arm"}
          and signature["kind"] in SIGNATURE_KINDS
          and (type(signature["arm"]) is int and signature["arm"] in (0, 1) or signature["arm"] == "unknown"),
          "audited failure lacks a valid public signature")
    return signature["kind"], signature["arm"]


def _signature_order(signature):
    return SIGNATURE_KINDS.index(signature[0]), signature[1] if type(signature[1]) is int else 2


def select(task, method, round_index, bank, current_policy_sha256, snapshot, permutations):
    """Choose seven cases from PRE-generation same-policy history only."""
    verify_bank(bank)
    verify_permutations(permutations)
    _need(task == bank["task"] and method in METHODS and type(round_index) is int and round_index in (0, 1)
          and _hash(current_policy_sha256), "invalid selection context")
    _need(type(snapshot) is list, "snapshot must be an ordered list of feedback records")
    cases = bank["cases"]
    by_id = {case["case_id"]: case for case in cases}
    known, excluded, seen_hashes = {}, [], []
    for feedback in snapshot:
        verify_feedback(feedback)
        identity, sha = feedback["identity"], feedback["feedback_sha256"]
        seen_hashes.append(sha)
        if identity["task"] != task or identity["policy_sha256"] != current_policy_sha256:
            excluded.append({"feedback_sha256": sha, "reason": "different_task_or_policy"})
            continue
        case_id = identity["case_id"]
        _need(case_id in by_id and identity["environment_identity"] == bank["environment_identity"]
              and identity["initial_identity"] == by_id[case_id]["initial_identity"], "same-policy history has different case/environment")
        if not feedback["outcome"]["audited"]:
            excluded.append({"feedback_sha256": sha, "reason": "unaudited_unknown"})
            continue
        if case_id in known:
            _need(known[case_id]["feedback_sha256"] == sha, "conflicting/duplicate same-policy case records")
        known[case_id] = feedback
    failures = {case_id: _signature(fb) for case_id, fb in known.items()
                if fb["outcome"]["environment_success"] is False}
    regression = [case["case_id"] for case in cases[:4]]
    anchor = min(failures, key=lambda cid: by_id[cid]["rank"]) if failures else cases[0]["case_id"]
    selected = set(regression) | {anchor}
    probe_count, probes, steps = 7 - len(selected), [], []
    frequencies = Counter(failures.values())
    fixed_ranks = list(range(7 * round_index, 40)) + list(range(7 * round_index))
    randomized_ranks = permutations["permutations"][f"{task}:{round_index}"]["ranks"]
    ordering = randomized_ranks if method == "C1" else fixed_ranks
    while len(selected) < 7:
        remaining = [case for case in cases if case["case_id"] not in selected]
        covered = {failures[cid] for cid in selected if cid in failures}
        step = {"remaining_case_ids": [case["case_id"] for case in remaining],
                "covered_signatures": [list(s) for s in sorted(covered, key=_signature_order)]}
        if method != "A1":
            chosen = next(cases[rank]["case_id"] for rank in ordering if cases[rank]["case_id"] not in selected)
            step.update(reason="frozen_random_permutation" if method == "C1" else "fixed_order", ranking=list(ordering))
        else:
            novel = [case["case_id"] for case in remaining if case["case_id"] in failures and failures[case["case_id"]] not in covered]
            ranked = sorted(novel, key=lambda cid: (frequencies[failures[cid]], *_signature_order(failures[cid]), by_id[cid]["rank"]))
            if ranked:
                chosen = ranked[0]
                step.update(reason="uncovered_failure_signature", ranking=[{"case_id": cid,
                    "signature": list(failures[cid]), "frequency": frequencies[failures[cid]]} for cid in ranked])
            else:
                distances = []
                for case in remaining:
                    comparisons = [{"case_id": sid, **feature_distance(case["features"], by_id[sid]["features"])}
                                   for sid in sorted(selected, key=lambda cid: by_id[cid]["rank"])]
                    valid = [item["distance"] for item in comparisons if item["distance"] is not None]
                    distances.append({"case_id": case["case_id"], "novelty": min(valid) if valid else None,
                                      "comparisons": comparisons})
                ranked = sorted((d for d in distances if d["novelty"] is not None),
                                key=lambda d: (-d["novelty"], by_id[d["case_id"]]["rank"]))
                chosen = ranked[0]["case_id"] if ranked else remaining[0]["case_id"]
                step.update(reason="public_feature_farthest" if ranked else "feature_unknown_fallback", ranking=distances)
        selected.add(chosen)
        probes.append(chosen)
        step["chosen_case_id"] = chosen
        steps.append(step)
    selected_ids = sorted(selected, key=lambda cid: by_id[cid]["rank"])
    artifact = {"schema": VERSION, "stage": "pre_generation", "task": task, "method": method,
        "round_index": round_index, "current_policy_sha256": current_policy_sha256,
        "environment_identity": bank["environment_identity"], "bank_sha256": bank["bank_sha256"],
        "snapshot_sha256": digest(seen_hashes), "snapshot_feedback_sha256": seen_hashes,
        "accepted_history": {cid: fb["feedback_sha256"] for cid, fb in sorted(known.items())}, "excluded_history": excluded,
        "permutations_sha256": permutations["permutations_sha256"],
        "regression_case_ids": regression, "anchor_case_id": anchor, "anchor_reason": "known_failure" if failures else "no_known_failure",
        "probe_count": probe_count, "probe_case_ids": probes, "selected_case_ids": selected_ids,
        "selected_initial_identities": {cid: by_id[cid]["initial_identity"] for cid in selected_ids},
        "selected_case_ranks": {cid: by_id[cid]["rank"] for cid in selected_ids},
        "failure_signature_counts": [{"signature": list(key), "count": frequencies[key]}
                                     for key in sorted(frequencies, key=_signature_order)], "selection_steps": steps}
    artifact["selection_sha256"] = digest(artifact)
    return artifact


def verify_selection(selection):
    _verify_hash(selection, "selection_sha256")
    _need(selection.get("schema") == VERSION and selection.get("stage") == "pre_generation", "not a pre-generation selection")
    ids, regression = selection["selected_case_ids"], selection["regression_case_ids"]
    _need(type(ids) is list and all(type(cid) is str for cid in ids) and len(ids) == len(set(ids)) == 7
          and type(regression) is list and all(type(cid) is str for cid in regression)
          and len(regression) == len(set(regression)) == 4 and set(regression) <= set(ids), "invalid seven-case selection")
    _need(selection.get("task") in PSM_TASKS and selection.get("method") in METHODS
          and type(selection.get("round_index")) is int and selection["round_index"] in (0, 1), "invalid selection protocol")
    for key in ("current_policy_sha256", "environment_identity", "bank_sha256", "snapshot_sha256", "permutations_sha256"):
        _need(_hash(selection.get(key)), "invalid selection " + key)
    initial, ranks = selection.get("selected_initial_identities"), selection.get("selected_case_ranks")
    _need(type(initial) is dict and set(initial) == set(ids) and all(_hash(value) for value in initial.values()),
          "invalid selected initial identities")
    _need(type(ranks) is dict and set(ranks) == set(ids) and all(type(value) is int and 0 <= value < 40 for value in ranks.values())
          and len(set(ranks.values())) == 7
          and [ranks[cid] for cid in regression] == list(range(4)), "invalid selection ranks/regression")
    anchor, probes = selection.get("anchor_case_id"), selection.get("probe_case_ids")
    _need(anchor in ids and selection.get("anchor_reason") in {"known_failure", "no_known_failure"}, "invalid anchor")
    base = set(regression) | {anchor}
    _need(type(probes) is list and all(type(cid) is str for cid in probes)
          and len(probes) == len(set(probes)) == 7 - len(base)
          and not set(probes).intersection(base) and base | set(probes) == set(ids)
          and type(selection.get("probe_count")) is int and selection["probe_count"] == len(probes), "invalid probe fill")


def write_selection(path, selection):
    """Exclusive immutable snapshot; scheduler must call before generation."""
    verify_selection(selection)
    with Path(path).open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(canonical_json(selection) + "\n")


def build_feedback_package(method, selection, parent_feedbacks):
    """Pure prompt projection: no method/case IDs/ranks/host hashes in payload.

    The 4000 limit counts Unicode characters of each canonical case JSON, NOT
    tokens. Whole non-protected events are dropped; required evidence overflow
    blocks the request. The prompt builder separately enforces full HTTP bytes.
    """
    verify_selection(selection)
    _need(method == selection["method"], "feedback method differs from selection")
    _need(type(parent_feedbacks) is list and len(parent_feedbacks) == 7, "seven parent feedback records required")
    by_id = {}
    for feedback in parent_feedbacks:
        verify_feedback(feedback)
        ident = feedback["identity"]
        case_id = ident["case_id"]
        _need(case_id in selection["selected_case_ids"] and case_id not in by_id and feedback["outcome"]["audited"] is True,
              "missing/duplicate/unaudited selected parent feedback")
        _need(ident["task"] == selection["task"] and ident["policy_sha256"] == selection["current_policy_sha256"]
              and ident["environment_identity"] == selection["environment_identity"]
              and ident["initial_identity"] == selection["selected_initial_identities"][case_id], "parent feedback identity differs")
        by_id[case_id] = feedback
    rows, audit = [], []
    blocked = False
    model_case_order = sorted(selection["selected_case_ids"], key=selection["selected_case_ranks"].get)
    for case_id in model_case_order:
        feedback = by_id[case_id]
        summary = {key: copy.deepcopy(value) for key, value in feedback["summary"].items() if key != "case_id"}
        row = {"summary": summary}
        window = trace_window(feedback)
        chosen = list(window["event_indices"])
        original, removed = [], []
        if method in {"B4", "C1", "A1"}:
            original = [public_event(feedback["events"][index]) for index in chosen]
            row["trace"] = copy.deepcopy(original)
            center = window["primary_event"]
            center = center if center is not None else len(feedback["events"]) - 1
            drop_order = sorted((index for index in chosen if index not in window["protected_indices"]),
                                key=lambda index: (-abs(index - center), index))
            while len(canonical_json(row)) > MAX_CASE_CHARACTERS and drop_order:
                index = drop_order.pop(0)
                removed.append(index)
                row["trace"] = [event for event in row["trace"] if event["primitive_index"] != index]
        size = len(canonical_json(row))
        blocked = blocked or method != "B2" and size > MAX_CASE_CHARACTERS
        audit.append({"case_id": case_id, "feedback_sha256": feedback["feedback_sha256"],
            "window": window, "removed_for_character_limit": removed, "final_characters": size,
            "final_utf8_bytes": len(canonical_json(row).encode("utf-8")),
            "truncated": bool(removed or window["omitted_indices"]),
            "unbound_or_invalid_output_diagnostics": copy.deepcopy(feedback["diagnostics"])})
        rows.append(row)
    payload = None if method == "B2" or blocked else {"cases": rows}
    result = {"schema": "repair-feedback-package-v2", "status": "feedback_preflight_blocked" if blocked else "ready", "blocked": blocked,
        "model_payload": payload, "model_payload_sha256": digest(payload) if payload is not None else None,
        "host_metadata": {"method": method, "selection_sha256": selection["selection_sha256"],
            "current_policy_sha256": selection["current_policy_sha256"], "case_character_limit": MAX_CASE_CHARACTERS,
            "model_case_order": model_case_order,
            "limit_unit": "Unicode characters of canonical per-case JSON, not tokens", "cases": audit}}
    result["package_sha256"] = digest(result)
    return result
