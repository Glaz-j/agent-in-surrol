"""Pure v2 selector/package fixtures; no model, environment or candidate run."""
import copy
import json
import math
from pathlib import Path
import random
import tempfile
import unittest

from repro.repair import feedback as feedback_module
from repro.repair import selection as module
from repro.repair.identity import digest
from tests.test_repair_feedback import (POLICY, ENVIRONMENT, BUNDLE, call, extract, identity,
                                       message, outcome, state, staged_failure)


def bank(task="PegTransfer", features=False):
    cases = []
    for rank in range(40):
        feature = None
        if features:
            fb = extract([call(0, "view_env_state")],
                         [message(state(grasp_point=(rank / 100, 0.0, 0.0), object_yaw=rank / 20))],
                         rank=rank, task=task, result=outcome(success=True))
            feature = feedback_module.initial_features(fb, source_bundle_sha256=BUNDLE,
                                                       paid_artifact_sha256=digest(["paid", task, rank]))
        cases.append({"case_id": identity(rank, task=task)["case_id"], "rank": rank,
                      "initial_identity": identity(rank, task=task)["initial_identity"], "features": feature})
    return module.freeze_bank(task, ENVIRONMENT, POLICY, BUNDLE, cases)


def result(rank=0, *, policy=POLICY, success=False, status="completed", steps=8, finish="stuck"):
    return extract(rank=rank, policy=policy, result=outcome(success=success, status=status, steps=steps, finish=finish))


def choose(method="A1", *, data=None, history=None, policy=POLICY, round_index=0):
    return module.select("PegTransfer", method, round_index, data or bank(), policy,
                         history or [], module.freeze_permutations())


def resign(value, key):
    value[key] = digest({k: v for k, v in value.items() if k != key})
    return value


class BankAndDistanceTests(unittest.TestCase):
    def test_exact_bank_and_source_provenance(self):
        data = bank(features=True)
        module.verify_bank(data)
        bad = copy.deepcopy(data["cases"])
        bad[0]["features"]["source_policy_sha256"] = "c" * 64
        resign(bad[0]["features"], "features_sha256")
        with self.assertRaisesRegex(ValueError, "paid B0"):
            module.freeze_bank("PegTransfer", ENVIRONMENT, POLICY, BUNDLE, bad)
        for cases in (data["cases"][:-1], [data["cases"][0]] * 40):
            with self.assertRaises(ValueError):
                module.freeze_bank("PegTransfer", ENVIRONMENT, POLICY, BUNDLE, cases)

    def test_unknown_is_not_zero_and_minimum_three_common_blocks(self):
        self.assertEqual(module.feature_distance(None, None), {"distance": None, "common_blocks": 0})
        one = {"blocks": {"a": {"kind": "linear", "value": 0}, "b": None}}
        self.assertIsNone(module.feature_distance(one, one)["distance"])
        full = {"blocks": {name: {"kind": "linear", "value": 0} for name in "abc"}}
        self.assertEqual(module.feature_distance(full, full), {"distance": 0.0, "common_blocks": 3})

    def test_circular_boundary_and_normalization(self):
        def features(theta):
            return {"blocks": {"x": {"kind": "linear", "value": 0.0},
                "y": {"kind": "linear", "value": 0.0},
                "yaw": {"kind": "circular", "value": [math.sin(theta), math.cos(theta)]}}}
        near = module.feature_distance(features(math.pi - 1e-5), features(-math.pi + 1e-5))
        far = module.feature_distance(features(0), features(math.pi))
        self.assertLess(near["distance"], 1e-8)
        self.assertAlmostEqual(far["distance"], 1 / 3, places=10)

    def test_frozen_permutations_are_local_and_tamper_evident(self):
        before = random.getstate()
        permutations = module.freeze_permutations()
        self.assertEqual(before, random.getstate())
        self.assertEqual(permutations, module.freeze_permutations())
        self.assertEqual(len(permutations["permutations"]), 6)
        for value in permutations["permutations"].values():
            self.assertEqual(sorted(value["ranks"]), list(range(40)))
        changed = copy.deepcopy(permutations)
        values = changed["permutations"]["PegTransfer:0"]["ranks"]
        values[0], values[1] = values[1], values[0]
        resign(changed, "permutations_sha256")
        with self.assertRaises(ValueError):
            module.verify_permutations(changed)


class SelectionTests(unittest.TestCase):
    def test_anchor_in_regression_needs_three_probes_and_outside_needs_two(self):
        inside = choose("B4", history=[result(1)])
        self.assertEqual(inside["anchor_case_id"], "opaque_01")
        self.assertEqual(inside["probe_count"], 3)
        self.assertEqual(inside["probe_case_ids"], ["opaque_04", "opaque_05", "opaque_06"])
        outside = choose("B4", history=[result(9), result(4)])
        self.assertEqual(outside["anchor_case_id"], "opaque_04")
        self.assertEqual(outside["probe_count"], 2)
        self.assertEqual(len(set(outside["selected_case_ids"])), 7)
        self.assertEqual(outside["regression_case_ids"], [f"opaque_{i:02d}" for i in range(4)])

    def test_no_old_policy_failure_leakage(self):
        new_policy = "f" * 64
        selection = choose("A1", policy=new_policy, history=[result(12, policy=POLICY)])
        self.assertEqual(selection["anchor_reason"], "no_known_failure")
        self.assertEqual(selection["anchor_case_id"], "opaque_00")
        self.assertEqual(selection["failure_signature_counts"], [])
        self.assertEqual(selection["excluded_history"][0]["reason"], "different_task_or_policy")

    def test_same_policy_wrong_environment_and_conflicting_attempts_refused(self):
        feedback = result(4)
        feedback["identity"]["environment_identity"] = "f" * 64
        resign(feedback, "feedback_sha256")
        with self.assertRaisesRegex(ValueError, "different case/environment"):
            choose(history=[feedback])
        with self.assertRaisesRegex(ValueError, "conflicting/duplicate"):
            choose(history=[result(4), result(4, success=True)])

    def test_fixed_and_random_orders_use_frozen_full_permutation(self):
        fixed = choose("B3", round_index=1)
        self.assertEqual(fixed["probe_case_ids"], ["opaque_07", "opaque_08", "opaque_09"])
        permutations = module.freeze_permutations()
        random_order = permutations["permutations"]["PegTransfer:0"]["ranks"]
        selected = choose("C1")
        expected = [f"opaque_{rank:02d}" for rank in random_order if rank not in {0, 1, 2, 3}][:3]
        self.assertEqual(selected["probe_case_ids"], expected)
        self.assertEqual(selected["permutations_sha256"], permutations["permutations_sha256"])

    def test_a1_uncovered_rare_signature_before_feature_search(self):
        history = [result(1), result(5, status="timeout"), result(6, status="timeout"), result(9, steps=50)]
        selected = choose("A1", history=history)
        self.assertEqual(selected["probe_case_ids"][:2], ["opaque_09", "opaque_05"])
        self.assertEqual(selected["selection_steps"][0]["reason"], "uncovered_failure_signature")
        self.assertEqual(selected["selection_steps"][0]["ranking"][0]["frequency"], 1)
        self.assertNotEqual(selected["probe_case_ids"][2], "opaque_06")

    def test_a1_farthest_and_quantized_ties(self):
        data = bank(features=True)
        selected = choose("A1", data=data)
        self.assertEqual(selected["selection_steps"][0]["reason"], "public_feature_farthest")
        self.assertEqual(selected["probe_case_ids"][0], "opaque_39")
        tied = copy.deepcopy(data["cases"])
        for case in tied:
            feature = case["features"]
            feature["blocks"] = copy.deepcopy(tied[0]["features"]["blocks"])
            resign(feature, "features_sha256")
        tie_bank = module.freeze_bank("PegTransfer", ENVIRONMENT, POLICY, BUNDLE, tied)
        self.assertEqual(choose("A1", data=tie_bank)["probe_case_ids"], ["opaque_04", "opaque_05", "opaque_06"])

    def test_unknown_features_use_rank_fallback_without_new_query(self):
        selected = choose()
        self.assertEqual(selected["probe_case_ids"], ["opaque_04", "opaque_05", "opaque_06"])
        self.assertTrue(all(s["reason"] == "feature_unknown_fallback" for s in selected["selection_steps"]))

    def test_selection_snapshot_is_immutable_before_new_feedback(self):
        history = [result(1)]
        frozen = choose(history=history)
        original = copy.deepcopy(frozen)
        history.append(result(39))
        self.assertEqual(frozen, original)
        self.assertNotIn(history[-1]["feedback_sha256"], frozen["snapshot_feedback_sha256"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "selection.json"
            module.write_selection(path, frozen)
            with self.assertRaises(FileExistsError):
                module.write_selection(path, frozen)
            self.assertEqual(json.loads(path.read_text(encoding="utf8")), original)

    def test_resigned_selection_with_invalid_regression_or_probe_contract_is_rejected(self):
        for key, value in (("probe_count", 2), ("probe_case_ids", ["opaque_00", "opaque_05", "opaque_06"]),
                           ("regression_case_ids", ["opaque_00", "opaque_01", "opaque_02", "opaque_04"]),
                           ("method", "unreviewed")):
            selected = choose()
            selected[key] = value
            resign(selected, "selection_sha256")
            with self.assertRaises(ValueError):
                module.verify_selection(selected)


class FeedbackPackageTests(unittest.TestCase):
    def selected_feedbacks(self, selection):
        return [result(selection["selected_case_ranks"][cid]) for cid in selection["selected_case_ids"]]

    def test_trace_conditions_have_byte_identical_model_view_and_no_host_identifiers(self):
        selected = choose("B4")
        feedbacks = self.selected_feedbacks(selected)
        payloads = []
        for method in ("B4", "C1", "A1"):
            equivalent = copy.deepcopy(selected)
            equivalent["method"] = method
            resign(equivalent, "selection_sha256")
            package = module.build_feedback_package(method, equivalent, feedbacks)
            payloads.append(module.canonical_json(package["model_payload"]))
            self.assertEqual(package["status"], "ready")
            self.assertEqual(package["host_metadata"]["method"], method)
        self.assertEqual(len(set(payloads)), 1)
        for forbidden in ("opaque_", "policy_sha256", "case_id", "rank", "host_diagnostics", "B4", "A1", POLICY):
            self.assertNotIn(forbidden, payloads[0])

    def test_b3_summary_and_b2_no_feedback(self):
        for method in ("B3", "B2"):
            selected = choose(method)
            package = module.build_feedback_package(method, selected, self.selected_feedbacks(selected))
            if method == "B2":
                self.assertIsNone(package["model_payload"])
            else:
                self.assertEqual(set(package["model_payload"]["cases"][0]), {"summary"})
                self.assertNotIn("arguments", module.canonical_json(package["model_payload"]))

    def test_payload_order_is_rank_order_independent_of_selection_or_feedback_order(self):
        selected = choose("B4")
        rows = self.selected_feedbacks(selected)
        original = module.build_feedback_package("B4", selected, rows)
        permuted = copy.deepcopy(selected)
        permuted["selected_case_ids"] = list(reversed(permuted["selected_case_ids"]))
        resign(permuted, "selection_sha256")
        rebuilt = module.build_feedback_package("B4", permuted, list(reversed(rows)))
        self.assertEqual(module.canonical_json(original["model_payload"]), module.canonical_json(rebuilt["model_payload"]))
        self.assertEqual(rebuilt["host_metadata"]["model_case_order"], selected["selected_case_ids"])

    def test_parent_feedback_must_match_all_seven_frozen_identities(self):
        selected = choose("B4")
        good = self.selected_feedbacks(selected)
        for bad in (good[:-1], good + [good[0]], [result(0, policy="f" * 64)] + good[1:],
                    [result(39)] + good[1:]):
            with self.assertRaises(ValueError):
                module.build_feedback_package("B4", selected, bad)

    def test_whole_event_truncation_and_required_event_overflow(self):
        selected = choose("B4")
        feedbacks = []
        for cid in selected["selected_case_ids"]:
            rank = selected["selected_case_ranks"][cid]
            calls = [call(i, "move_to", step=i + 1, consumed=1, xyz=[i, 0, 0],
                          summary={"reached": True}) for i in range(12)]
            fb = extract(calls, [], rank=rank)
            # Public but verbose scalar argument: never cut in its middle.
            for event in fb["events"]:
                event["arguments"]["synthetic_text"] = "中" * 700
            resign(fb, "feedback_sha256")
            feedbacks.append(fb)
        package = module.build_feedback_package("B4", selected, feedbacks)
        self.assertEqual(package["status"], "ready")
        for case, audit in zip(package["model_payload"]["cases"], package["host_metadata"]["cases"]):
            self.assertLessEqual(len(module.canonical_json(case)), module.MAX_CASE_CHARACTERS)
            self.assertTrue(audit["removed_for_character_limit"])
            self.assertTrue({10, 11} <= {event["primitive_index"] for event in case["trace"]})
            self.assertGreater(audit["final_utf8_bytes"], audit["final_characters"])
        feedbacks[0]["events"][-1]["arguments"]["synthetic_text"] = "中" * 5000
        resign(feedbacks[0], "feedback_sha256")
        blocked = module.build_feedback_package("B4", selected, feedbacks)
        self.assertEqual(blocked["status"], "feedback_preflight_blocked")
        self.assertIs(blocked["blocked"], True)
        self.assertIsNone(blocked["model_payload"])


if __name__ == "__main__":
    unittest.main()
