"""Archive-only descriptive search treatment diagnostic; stdlib, no selector import."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
import hashlib
import json
from pathlib import Path

ARCHIVE_NAME = "archive-78ba27d-repair-v3-checkpoint30"
SUITE = "runs/repair-development-v3-20261107"
MANIFEST = "3b68cabe1553b8d984c25bab3154f2d345f1765425188bf9ec1b56eaa0cc45f5"
METHODS = ("B2", "B3", "B4", "C1", "A1")
TASKS = ("BiPegTransfer", "NeedleRegrasp", "PegTransfer")
FALLBACK_SIGNATURES = {"horizon_failure", "wall_timeout_failure", "policy_exception_unlocated",
                       "false_success_finish", "other_failure"}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(canonical(value).encode("utf-8"))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def verify_hash(obj, key):
    need(obj[key] == digest({k: v for k, v in obj.items() if k != key}), f"bad {key}")


def fraction(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "fraction": numerator / denominator if denominator else None}


class Archive:
    def __init__(self, path):
        self.path = path.resolve()
        need(self.path.name == ARCHIVE_NAME, "only the named immutable archive is permitted")
        self.evidence = {}

    def bytes(self, relative):
        path = (self.path / relative).resolve()
        need(path.is_relative_to(self.path), "path escapes archive")
        raw = path.read_bytes()
        self.evidence[relative] = {"sha256": sha(raw), "bytes": len(raw)}
        return raw

    def json(self, relative):
        return json.loads(self.bytes(relative).decode("utf-8"))


def overlap(a, b, ranks):
    left, right = set(a), set(b)
    shared, union = left & right, left | right
    ordered = lambda ids: sorted(ids, key=ranks.get)
    return {"left_count": len(left), "right_count": len(right),
            "intersection_count": len(shared), "union_count": len(union),
            "jaccard": len(shared) / len(union) if union else None,
            "exact_equal": left == right,
            "intersection_case_ids": ordered(shared),
            "intersection_ranks": [ranks[x] for x in ordered(shared)],
            "left_only_ranks": [ranks[x] for x in ordered(left - right)],
            "right_only_ranks": [ranks[x] for x in ordered(right - left)]}


def geometry(cases, task):
    rows = []
    for case in cases:
        feature = case.get("features")
        # The pinned three-task contract has seven blocks per PSM arm.
        arms = range(1 if task == "PegTransfer" else 2)
        expected = {f"arm{arm}:{field}:{axis}" for arm in arms
                    for field in ("grasp_point", "place_point") for axis in range(3)}
        expected.update(f"arm{arm}:object_yaw" for arm in arms)
        blocks = (feature or {}).get("blocks", {})
        if feature:
            need(set(blocks) == expected, "unexpected frozen feature block schema")
            verify_hash(feature, "features_sha256")
        missing = sorted(k for k in expected if blocks.get(k) is None)
        rows.append({"case_id": case["case_id"], "rank": case["rank"],
                     "feature_object_missing": feature is None,
                     "expected_blocks": len(expected), "missing_blocks": len(missing),
                     "missing_block_names": missing,
                     "available_blocks": len(expected) - len(missing)})
    missing = sum(x["missing_blocks"] for x in rows)
    total = sum(x["expected_blocks"] for x in rows)
    return {"cases": len(rows), "missing_blocks": fraction(missing, total),
            "feature_object_missing": sum(x["feature_object_missing"] for x in rows),
            "cases_with_any_missing_blocks": sum(x["missing_blocks"] > 0 for x in rows),
            "cases_with_fewer_than_three_available_blocks": sum(x["available_blocks"] < 3 for x in rows),
            "per_case": rows}


def a1_summary(archive, slot, selection, bank):
    snapshot = archive.json(f"{SUITE}/slots/{slot}/snapshot.json")
    by_hash = {f["feedback_sha256"]: f for f in snapshot["feedbacks"]}
    accepted = []
    for case_id, feedback_sha in selection["accepted_history"].items():
        fb = by_hash[feedback_sha]
        verify_hash(fb, "feedback_sha256")
        need(fb["identity"]["case_id"] == case_id and fb["identity"]["task"] == selection["task"]
             and fb["identity"]["policy_sha256"] == selection["current_policy_sha256"]
             and fb["outcome"]["audited"] is True, "accepted snapshot identity differs")
        accepted.append(fb)
    failures = [fb for fb in accepted if fb["outcome"]["environment_success"] is False]
    signatures = [fb["summary"].get("primary_signature") for fb in failures]
    counts = Counter((s["kind"], str(s["arm"])) for s in signatures if s is not None)
    recorded = Counter({(r["signature"][0], str(r["signature"][1])): r["count"]
                        for r in selection["failure_signature_counts"]})
    need(counts == recorded, "recorded signature counts differ from accepted snapshot")
    failure_rows = [{"case_id": fb["identity"]["case_id"], "feedback_sha256": fb["feedback_sha256"],
                     "signature": fb["summary"].get("primary_signature")}
                    for fb in failures]
    comparisons = [c for step in selection["selection_steps"] for r in step["ranking"]
                   if isinstance(r, dict) for c in r.get("comparisons", [])]
    ranking_rows = [r for step in selection["selection_steps"] for r in step["ranking"]
                    if isinstance(r, dict) and "novelty" in r]
    by_id = {c["case_id"]: c for c in bank["cases"]}
    return {"slot_id": slot, "task": selection["task"], "round_index": selection["round_index"],
            "current_policy_sha256": selection["current_policy_sha256"],
            "snapshot_records": len(snapshot["feedbacks"]), "accepted_same_policy_records": len(accepted),
            "known_successes": sum(f["outcome"]["environment_success"] is True for f in accepted),
            "known_failures": len(failures),
            "accepted_unknown_verdicts": sum(type(f["outcome"]["environment_success"]) is not bool for f in accepted),
            "bank_cases_without_accepted_same_policy_history": len(bank["cases"]) - len(accepted),
            "excluded_history_reasons": dict(Counter(r["reason"] for r in selection["excluded_history"])),
            "missing_signature": fraction(sum(s is None for s in signatures), len(failures)),
            "unknown_arm_signature": fraction(sum(s is not None and s.get("arm") == "unknown" for s in signatures), len(failures)),
            "unlocated_fallback_signature": fraction(sum(s is not None and s["kind"] in FALLBACK_SIGNATURES for s in signatures), len(failures)),
            "failure_signature_counts": selection["failure_signature_counts"], "failure_rows": failure_rows,
            "recorded_selection_reasons": dict(Counter(s["reason"] for s in selection["selection_steps"])),
            "recorded_geometry_comparisons": {
                "scope": "comparison entries as recorded, repeated pairs counted repeatedly; selector not rerun",
                "missing_distance": fraction(sum(c["distance"] is None for c in comparisons), len(comparisons)),
                "common_blocks_below_three": sum(c["common_blocks"] < 3 for c in comparisons),
                "missing_novelty": fraction(sum(r["novelty"] is None for r in ranking_rows), len(ranking_rows))},
            "geometry_selected7": geometry([by_id[c] for c in selection["selected_case_ids"]], selection["task"]),
            "geometry_probes": geometry([by_id[c] for c in selection["probe_case_ids"]], selection["task"])}


def payload_summary(archive, slot, selection):
    prefix = f"{SUITE}/slots/{slot}"
    feedback = archive.json(f"{prefix}/feedback.json")
    metadata = archive.json(f"{prefix}/prompt_metadata.json")
    raw_request = archive.bytes(f"{prefix}/request.body.json")
    request = json.loads(raw_request.decode("utf-8"))
    verify_hash(feedback, "package_sha256")
    payload, host = feedback["model_payload"], feedback["host_metadata"]
    need(feedback["status"] == "ready" and payload is not None, "feedback unavailable")
    text = canonical(payload)
    need(digest(payload) == feedback["model_payload_sha256"] == metadata["feedback_model_payload_sha256"], "payload hash differs")
    need(sha(raw_request) == metadata["request_sha256"], "raw request hash differs")
    users = [m["content"] for m in request["messages"] if m["role"] == "user"]
    need(len(users) == 1 and users[0].endswith("\n\nPublic development evidence:\n" + text), "payload not exact request suffix")
    need(len(payload["cases"]) == len(host["cases"]) == 7, "expected seven payload cases")
    need(host["model_case_order"] == selection["selected_case_ids"], "model case mapping differs")
    rows = []
    for case, recorded, case_id in zip(payload["cases"], host["cases"], host["model_case_order"]):
        need(recorded["case_id"] == case_id, "host case order differs")
        encoded = canonical(case)
        need(len(encoded) == recorded["final_characters"] and len(encoded.encode("utf-8")) == recorded["final_utf8_bytes"], "case length differs")
        trace = case.get("trace", [])
        visible = [e["primitive_index"] for e in trace]
        window = recorded["window"]
        removed = recorded["removed_for_character_limit"]
        if selection["method"] == "B4":
            need(visible == [i for i in window["event_indices"] if i not in removed], "actual visible trace differs from recorded window")
        else:
            need("trace" not in case, "B3 unexpectedly has trace")
        returns = [r for e in trace for r in e.get("public_returns", [])]
        rows.append({"case_id": case_id, "rank": selection["selected_case_ranks"][case_id],
                     "feedback_sha256": recorded["feedback_sha256"],
                     "characters": len(encoded), "utf8_bytes": len(encoded.encode("utf-8")),
                     "environment_success_in_summary": case["summary"]["environment_success"],
                     "visible_trace_events": len(trace), "visible_primitive_indices": visible,
                     "visible_public_returns": len(returns),
                     "visible_incomplete_public_returns": sum(r.get("complete") is not True for r in returns),
                     "recorded_source_event_count": len(window["event_indices"]) + len(window["omitted_indices"]),
                     "recorded_window_events": len(window["event_indices"]),
                     "recorded_window_omitted_events": len(window["omitted_indices"]),
                     "events_removed_for_character_limit": len(removed),
                     "source_window_truncated_flag": recorded["truncated"],
                     "unbound_or_invalid_public_output_diagnostics": len(recorded["unbound_or_invalid_output_diagnostics"])})
    return {"slot_id": slot, "task": selection["task"], "round_index": selection["round_index"],
            "method": selection["method"], "current_policy_sha256": selection["current_policy_sha256"],
            "payload_sha256": feedback["model_payload_sha256"], "request_sha256": sha(raw_request),
            "payload_characters": len(text), "payload_utf8_bytes": len(text.encode("utf-8")),
            "request_bytes": len(raw_request), "request_user_characters": len(users[0]),
            "payload_exactly_present_in_actual_request": True,
            "visible_trace_events": sum(r["visible_trace_events"] for r in rows),
            "visible_public_returns": sum(r["visible_public_returns"] for r in rows),
            "visible_incomplete_public_returns": sum(r["visible_incomplete_public_returns"] for r in rows),
            "events_removed_for_character_limit": sum(r["events_removed_for_character_limit"] for r in rows),
            "cases_with_character_limit_removal": sum(r["events_removed_for_character_limit"] > 0 for r in rows),
            "per_case": rows}


def build(archive_path):
    archive = Archive(archive_path)
    manifest = archive.json(f"{SUITE}/manifest.json")
    need(manifest["identity_sha256"] == MANIFEST == digest(manifest["identity"]), "frozen manifest mismatch")
    plans = manifest["identity"]["slots"]
    need(len(plans) == 30, "expected complete 30-slot plan")
    selections, slot_rows = {}, []
    for plan in plans:
        slot = plan["slot_id"]
        selection = archive.json(f"{SUITE}/slots/{slot}/selection.json")
        terminal = archive.json(f"{SUITE}/slots/{slot}/terminal.json")
        verify_hash(selection, "selection_sha256")
        need(terminal["manifest_sha256"] == MANIFEST and terminal["slot_id"] == slot, "terminal identity mismatch")
        need(terminal["status"] in {"accepted", "candidate_rejected"}, "nonclosed generation slot")
        need(selection["method"] == plan["method"] and selection["round_index"] == plan["round_index"]
             and selection["task"] == plan["task"] and len(set(selection["selected_case_ids"])) == 7, "selection differs from plan")
        selections[(plan["task"], plan["round_index"], plan["method"])] = selection
        slot_rows.append({"slot_id": slot, "status": terminal["status"], "task": plan["task"],
                          "round_index": plan["round_index"], "method": plan["method"],
                          "current_policy_sha256": selection["current_policy_sha256"],
                          "generation_parent_sha256": terminal["generation_parent_sha256"],
                          "selected_case_ids": selection["selected_case_ids"],
                          "selected_ranks": [selection["selected_case_ranks"][c] for c in selection["selected_case_ids"]],
                          "probe_case_ids_in_sampling_order": selection["probe_case_ids"],
                          "probe_ranks_in_sampling_order": [selection["selected_case_ranks"][c] for c in selection["probe_case_ids"]]})
    overlaps, a1, payloads, banks = [], [], [], {}
    for task in TASKS:
        bank = manifest["identity"]["banks"][task]
        verify_hash(bank, "bank_sha256")
        ranks = {c["case_id"]: c["rank"] for c in bank["cases"]}
        need(len(ranks) == 40, "expected 40-case bank")
        banks[task] = geometry(bank["cases"], task)
        for round_index in (0, 1):
            for left, right in combinations(METHODS, 2):
                l, r = selections[task, round_index, left], selections[task, round_index, right]
                overlaps.append({"task": task, "round_index": round_index, "left": left, "right": right,
                                 "same_current_policy": l["current_policy_sha256"] == r["current_policy_sha256"],
                                 "selected7": overlap(l["selected_case_ids"], r["selected_case_ids"], ranks),
                                 "probes": overlap(l["probe_case_ids"], r["probe_case_ids"], ranks)})
            sel = selections[task, round_index, "A1"]
            a1.append(a1_summary(archive, f"{task}_A1_r{round_index}", sel, bank))
            for method in ("B3", "B4"):
                sel = selections[task, round_index, method]
                payloads.append(payload_summary(archive, f"{task}_{method}_r{round_index}", sel))
    for file in ("selection.py", "feedback.py", "prompts.py", "identity.py"):
        archive.bytes(f"repro/repair/{file}")
    return {"schema": "repair-v3-archive-selection-diagnostic-v1", "archive": ARCHIVE_NAME,
            "manifest_identity_sha256": MANIFEST, "closed_search_slots": len(slot_rows),
            "reader_source_sha256": sha(Path(__file__).read_bytes()),
            "scope": "search30 archived records only; no live/final files, selector execution, model or simulation",
            "limitations": [
                "Descriptive treatment exposure, not causal attribution or a method comparison outcome.",
                "Selected7 are gate/probe subsets of the 40-case development bank, not full-bank evaluation.",
                "B2 selects gate cases but receives no feedback and always generates from P0; round1 gate parent can differ.",
                "Different round1 incumbents mean overlapping case IDs need not mean equal trajectories or feedback.",
                "Initial geometry remains frozen paid P0 public-state features, not new incumbent observations.",
                "Unknown arm / unlocated failure signature is separate from unknown verdict and unobserved bank cases.",
                "B3 intentionally has summary only; its host window metadata is not a trace delivered to the model.",
                "Characters and UTF8 bytes are not tokenizer counts; source-window truncation differs from character-limit removal.",
                "This checks recorded hashes/mappings and request suffixes; it does not replace the independent full artifact audit."
            ], "slots": slot_rows, "pairwise_overlaps": overlaps, "a1_diagnostics": a1,
            "initial_geometry_all40": banks, "b3_b4_payloads": payloads,
            "input_evidence": archive.evidence}


def markdown(report):
    lines = ["# Archived search30 treatment-exposure diagnostic", "",
             f"Only `{ARCHIVE_NAME}` was read. Frozen manifest `{MANIFEST}`; 30/30 closed search slots.", "",
             "No selector was rerun and no final results were read. These are descriptive exposures, not evidence of causal benefit.", "",
             "## Actual selected ranks (zero-based, fixed bank order)", "",
             "| Task | Round | Method | Selected7 | Probes (sampling order) |", "|---|---:|---|---|---|"]
    for r in report["slots"]:
        lines.append(f"| {r['task']} | {r['round_index']} | {r['method']} | {r['selected_ranks']} | {r['probe_ranks_in_sampling_order']} |")
    lines += ["", "All ten method pairs per task/round, exact IDs, intersections, unions and Jaccards are in JSON.", "",
              "| Task | Round | Pair | Selected intersection | Probe intersection | Same incumbent |", "|---|---:|---|---:|---:|---|"]
    for r in report["pairwise_overlaps"]:
        if (r["left"], r["right"]) in {("B3", "B4"), ("B4", "C1"), ("B4", "A1"), ("C1", "A1")}:
            p = r["probes"]
            lines.append(f"| {r['task']} | {r['round_index']} | {r['left']}/{r['right']} | {r['selected7']['intersection_count']}/7 | {p['intersection_count']} ({p['left_count']},{p['right_count']}) | {r['same_current_policy']} |")
    lines += ["", "## A1 uncertainty and geometry", "",
              "Signature denominators include only accepted, audited same-policy failures. A zero denominator is `null`, not zero uncertainty.", "",
              "| Task | Round | Known history / 40 | Known failures | Unknown-arm signatures | Unlocated fallback | Selection reasons |", "|---|---:|---:|---:|---|---|---|"]
    for r in report["a1_diagnostics"]:
        u, f = r["unknown_arm_signature"], r["unlocated_fallback_signature"]
        lines.append(f"| {r['task']} | {r['round_index']} | {r['accepted_same_policy_records']}/40 | {r['known_failures']} | {u['numerator']}/{u['denominator']} | {f['numerator']}/{f['denominator']} | {r['recorded_selection_reasons']} |")
    for task, g in report["initial_geometry_all40"].items():
        m = g["missing_blocks"]
        lines.append(f"\n- {task}: {m['numerator']}/{m['denominator']} initial feature blocks missing; {g['cases_with_any_missing_blocks']}/40 cases have any missing block; {g['feature_object_missing']}/40 missing feature objects.")
    lines += ["", "## Actual B3/B4 model payload", "",
              "Canonical JSON payload length is confirmed against the exact suffix of each raw request. B3 trace count zero is the intended summary-only treatment.", "",
              "| Task | Round | Method | Payload characters | UTF8 bytes | Visible trace events | Removed by 4000-character limit |", "|---|---:|---|---:|---:|---:|---:|"]
    for r in report["b3_b4_payloads"]:
        lines.append(f"| {r['task']} | {r['round_index']} | {r['method']} | {r['payload_characters']} | {r['payload_utf8_bytes']} | {r['visible_trace_events']} | {r['events_removed_for_character_limit']} |")
    lines += ["", "## Interpretation boundaries", ""]
    lines += [f"- {line}" for line in report["limitations"]]
    lines += ["", "Definitions: archived `selection.py:142-182` (failure eligibility/signature), `selection.py:199-217` (recorded A1 reasons), `selection.py:272-329` (payload window and character cap), `feedback.py:398-407` (fallback signature), `feedback.py:503-541` (initial public geometry), `prompts.py:195-202` (request serialization). Source files and all read artifacts have byte hashes in JSON.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    owned = Path(__file__).resolve().parent
    output = args.output.resolve()
    need(output.parent == owned, "output must be a fresh immediate child of this ignored diagnostic directory")
    need(not output.exists(), "refusing overwrite")
    report = build(args.archive)
    output.mkdir()
    (output / "diagnostic.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    (output / "diagnostic.md").write_text(markdown(report), encoding="utf-8", newline="\n")
    print(json.dumps({"closed_slots": report["closed_search_slots"], "overlap_pairs": len(report["pairwise_overlaps"]),
                      "a1_slots": len(report["a1_diagnostics"]), "payloads": len(report["b3_b4_payloads"]),
                      "input_files": len(report["input_evidence"]), "output": str(output)}))


if __name__ == "__main__":
    main()
