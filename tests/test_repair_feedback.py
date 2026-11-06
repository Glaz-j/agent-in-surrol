"""Small synthetic public outputs; no simulator, model or policy execution."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from repro.repair import feedback as module
from repro.repair.identity import digest

POLICY = "a" * 64
ENVIRONMENT = "b" * 64
BUNDLE = "d" * 64


def identity(rank=0, policy=POLICY, task="PegTransfer"):
    return {"task": task, "policy_sha256": policy, "case_id": f"opaque_{rank:02d}",
            "environment_identity": ENVIRONMENT, "initial_identity": digest([task, "scene", rank])}


def outcome(success=False, steps=8, status="completed", finish="stuck", audited=True):
    return {"audited": audited, "environment_success": success, "status": status,
            "env_steps": steps, "max_episode_steps": 50, "finish_status": finish}


def state(step=0, *, arm=0, holding=False, object_z=0.0, **changes):
    fields = {"step": step, "steps_left": 50 - step, "tip_pos": (0.0, 0.0, 0.0), "tip_euler": (0.0, 0.0, 0.0),
        "jaw_opening": 0.1, "object_pos": (0.0, 0.0, object_z), "object_yaw": 0.0,
        "grasp_point": (0.0, 0.0, 0.0), "achieved_goal": (0.0, 0.0, object_z),
        "desired_goal": (0.1, 0.1, 0.1), "goal_dist": 0.1, "holding": holding,
        "success": False, "terminated": False, "truncated": False, "world_scale": 5.0,
        "place_point": (0.1, 0.1, 0.1), "arm": arm, "n_arms": 1}
    fields.update(changes)
    return "State(" + ", ".join(f"{key}={value!r}" for key, value in fields.items()) + ")"


def move(target=(0.0, 0.0, 0.1), *, reached=True, steps=3, start=(0.0, 0.0, 0.0), distance=0.0):
    fields = {"target_xyz": target, "start_xyz": start, "final_xyz": target, "final_dist": distance,
        "reached": reached, "steps_used": steps, "max_steps": steps, "terminated": False,
        "truncated": False, "final_angle": 0.0, "angle_error": 0.0, "angle_reached": True, "rot_kind": "yaw"}
    return "Move(" + ", ".join(f"{key}={value!r}" for key, value in fields.items()) + ")"


def call(index, tool, *, step=0, arm=0, consumed=None, summary=None, **kwargs):
    return {"index": index, "tool": tool, "kwargs": {"arm": arm, **kwargs},
        "summary": {"step": step, "terminated": False, "truncated": False, **(summary or {})},
        "stateful": tool != "view_env_state", "env_steps": consumed, "error": None,
        "started_at": 9876543210.0, "elapsed_s": 1.0}


def message(text, cell=1, **extra):
    return {"role": "tool", "content": json.dumps({"cell": cell, "stdout": text, **extra})}


def extract(calls=None, messages=None, *, rank=0, policy=POLICY, task="PegTransfer", result=None):
    calls, messages = calls or [], messages or []
    return module.extract_feedback(identity(rank, policy, task), result or outcome(), messages, calls,
        source_hashes={"calls": digest(calls), "messages": digest(messages)})


def staged_failure(*, held=False):
    calls = [call(0, "view_env_state"),
        call(1, "set_gripper", step=2, consumed=2, close=True, steps=2, summary={"grasp_constraint": False}),
        call(2, "move_to", step=5, consumed=3, xyz=[0.0, 0.0, 0.1], summary={"reached": True, "final_dist": 0.0}),
        call(3, "view_env_state", step=5),
        call(4, "move_to", step=7, consumed=2, xyz=[0.3, 0.0, 0.1], summary={"reached": False, "final_dist": 0.2}),
        call(5, "set_gripper", step=8, consumed=1, close=False, steps=1, summary={"grasp_constraint": False}),
        call(6, "view_env_state", step=8)]
    messages = [message(state()), message(move() + "\n" + state(5, holding=held, object_z=0.1 if held else 0.0), cell=2),
                message(move((0.3, 0.0, 0.1), reached=False, steps=2, distance=0.2) + "\n" + state(8), cell=3)]
    return calls, messages


class PublicParsingTests(unittest.TestCase):
    def test_literals_and_precise_field_spans(self):
        text = "prefix中文 " + state() + " suffix"
        records, issues = module.parse_public_reprs(text, {"file": "fixture", "sha256": "c" * 64})
        self.assertFalse(issues)
        self.assertTrue(records[0]["complete"])
        span = records[0]["field_sources"]["holding"]["span"]
        self.assertEqual(text[slice(*span)], "False")
        self.assertEqual(records[0]["fields"]["tip_pos"], [0.0, 0.0, 0.0])

    def test_unsafe_nested_expressions_never_execute(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "must_not_exist"
            bad = f"State(step=__import__('pathlib').Path({str(target)!r}).write_text('bad'))"
            for text in (bad, "State(step=(lambda: 99)())", "State(step=float('nan'))",
                         "State(step=1, step=2)", "State(private_obs=(1,2,3))", "State(step=1e999)"):
                records, issues = module.parse_public_reprs(text, {})
                self.assertFalse(records, text)
                self.assertEqual(issues[0]["reason"], "invalid_repr")
            self.assertFalse(target.exists())

    def test_truncated_and_incomplete_reprs_remain_explicit(self):
        records, issues = module.parse_public_reprs("State(step=0,", {})
        self.assertFalse(records)
        self.assertEqual(issues[0]["reason"], "truncated_repr")
        records, issues = module.parse_public_reprs("State(step=0, arm=0)", {})
        self.assertFalse(records[0]["complete"])
        self.assertEqual(issues[0]["reason"], "incomplete_repr")

    def test_nested_movepair_is_data_not_executed_constructors(self):
        records, issues = module.parse_public_reprs("MovePair(first=" + move() + ", second=" + move() + ")", {})
        self.assertFalse(issues)
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0]["complete"])
        self.assertEqual(records[0]["fields"]["second"]["kind"], "Move")


class PublicFeedbackTests(unittest.TestCase):
    def test_private_fields_assistant_text_and_timestamps_never_enter_events(self):
        calls = [call(0, "view_env_state")]
        calls[0]["summary"]["private_obs"] = {"contact": "SECRET"}
        calls[0]["kwargs"]["step"] = {"private_obs": "SECRET"}
        fb = extract(calls, [{"role": "assistant", "content": state()}])
        self.assertEqual(fb["printed_records"], [])
        self.assertNotIn("SECRET", json.dumps(fb))
        self.assertNotIn("started_at", json.dumps(fb))
        self.assertEqual(fb["summary"]["goal_dist"], None)

    def test_ambiguous_step_arm_is_unknown_not_first_match(self):
        fb = extract([call(0, "view_env_state"), call(1, "view_env_state")], [message(state())])
        self.assertIsNone(fb["printed_records"][0]["event_index"])
        self.assertEqual(fb["printed_records"][0]["candidate_event_indices"], [0, 1])
        self.assertIsNone(fb["summary"]["goal_dist"])
        features = module.initial_features(fb, source_bundle_sha256=BUNDLE, paid_artifact_sha256="e" * 64)
        self.assertTrue(all(value is None for value in features["blocks"].values()))

    def test_conflicting_outputs_are_unknown_and_last_goal_does_not_fall_back(self):
        fb = extract([call(0, "view_env_state"), call(1, "view_env_state", step=1)],
            [message(state()), message(state(1, goal_dist=0.1) + "\n" + state(1, goal_dist=0.2), 2)])
        self.assertIsNone(fb["summary"]["goal_dist"])
        returned = module.public_event(fb["events"][1])["public_returns"]
        self.assertIsNone(returned[0]["fields"])
        self.assertEqual(returned[0]["unknown_reason"], "conflicting_public_outputs")
        fb = extract([call(0, "view_env_state")], [message(state() + "\nState(step=")])
        self.assertIsNone(fb["summary"]["goal_dist"])

    def test_stage_label_does_not_equate_close_constraint_with_failed_grasp(self):
        calls, messages = staged_failure(held=True)
        fb = extract(calls, messages)
        self.assertEqual(fb["summary"]["primary_signature"], {"kind": "move_unreached_then_release", "arm": 0})
        self.assertFalse(any(s["kind"] == "post_lift_not_holding" for s in fb["signatures"]))
        calls, messages = staged_failure(held=False)
        fb = extract(calls, messages)
        self.assertEqual(fb["summary"]["primary_signature"], {"kind": "post_lift_not_holding", "arm": 0})

    def test_missing_post_lift_state_does_not_infer_holding(self):
        calls, messages = staged_failure(held=False)
        messages[1] = message(move(), cell=2)
        fb = extract(calls, messages)
        self.assertEqual(fb["summary"]["primary_signature"]["kind"], "move_unreached_then_release")

    def test_native_success_suppresses_failure_labels_and_terminated_waypoint(self):
        calls, messages = staged_failure()
        self.assertEqual(extract(calls, messages, result=outcome(success=True))["signatures"], [])
        calls[4]["summary"]["terminated"] = True
        fb = extract(calls, [message(state())])
        self.assertEqual(fb["summary"]["primary_signature"]["kind"], "other_failure")

    def test_fallback_order_and_unaudited_outcome(self):
        cases = ((outcome(steps=50, status="timeout", finish="success"), "horizon_failure"),
                 (outcome(status="timeout", finish="success"), "wall_timeout_failure"),
                 (outcome(finish="success"), "false_success_finish"), (outcome(), "other_failure"))
        for result, expected in cases:
            self.assertEqual(extract(result=result)["summary"]["primary_signature"]["kind"], expected)
        fb = extract(result=outcome(success=None, status="unknown", audited=False))
        self.assertEqual(fb["signatures"], [])
        with self.assertRaises(ValueError):
            extract(result=outcome(success=False, audited=False))

    def test_exception_class_only_and_no_guessed_primitive_from_partial_cell_mapping(self):
        fb = extract([call(0, "view_env_state")], [message(state(), exception="ValueError: /private/host/path")])
        self.assertEqual(fb["summary"]["exception_classes"], ["ValueError"])
        self.assertNotIn("/private/host/path", json.dumps(fb))
        self.assertIsNone(fb["signatures"][0]["event_index"])
        self.assertEqual(fb["signatures"][0]["kind"], "policy_exception_unlocated")
        ledger = call(0, "move_to", xyz=[0, 0, 0])
        ledger["error"] = "ValueError: /private/host/path"
        located = extract([ledger], [])
        self.assertEqual(located["signatures"][0]["kind"], "policy_exception")
        self.assertEqual(located["signatures"][0]["event_index"], 0)

    def test_feature_initial_provenance_and_policy_version_independence(self):
        fb = extract([call(0, "view_env_state")], [message(state(object_yaw=3.141592653589793))])
        feature = module.initial_features(fb, source_bundle_sha256=BUNDLE, paid_artifact_sha256="e" * 64)
        self.assertEqual(feature["source_policy_sha256"], POLICY)
        self.assertEqual(feature["feedback_sha256"], fb["feedback_sha256"])
        self.assertEqual(len(feature["blocks"]), 7)
        self.assertAlmostEqual(feature["blocks"]["arm0:object_yaw"]["value"][1], -1)
        self.assertEqual(feature["blocks"]["arm0:place_point:0"]["value"], 0.2)
        missing = extract([call(0, "view_env_state", arm=1)], [message(state(arm=1, n_arms=2))], task="BiPegTransfer")
        feature = module.initial_features(missing, source_bundle_sha256=BUNDLE, paid_artifact_sha256="e" * 64)
        self.assertTrue(all(v is None for k, v in feature["blocks"].items() if k.startswith("arm0:")))

    def test_real_state_after_first_motion_cannot_be_initial_feature(self):
        calls = [call(0, "move_to", consumed=0, xyz=[0, 0, 0]), call(1, "view_env_state")]
        fb = extract(calls, [message(state())])
        feature = module.initial_features(fb, source_bundle_sha256=BUNDLE, paid_artifact_sha256="e" * 64)
        self.assertTrue(all(v is None for v in feature["blocks"].values()))

    def test_loader_reads_only_public_whitelist_and_actual_byte_hashes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "native_replay").mkdir()
            raw = json.dumps([message(state())]).encode()
            (root / "native_replay/messages.json").write_bytes(raw)
            (root / "calls.jsonl").write_text(json.dumps(call(0, "view_env_state")) + "\n", encoding="utf8")
            (root / "host_diagnostics").mkdir()
            (root / "host_diagnostics/observation.json").write_text("DO NOT READ", encoding="utf8")
            fb = module.load_public_feedback(root, identity(), outcome())
            self.assertEqual(fb["source_hashes"]["messages"], module.hashlib.sha256(raw).hexdigest())
            with self.assertRaises(ValueError):
                module.load_public_feedback(root, identity(), outcome(), message_file="host_diagnostics/observation.json")

    def test_hash_mismatch_is_not_accepted(self):
        fb = extract()
        fb["outcome"]["environment_success"] = True
        with self.assertRaisesRegex(ValueError, "hash"):
            module.verify_feedback(fb)

    def test_missing_match_keys_and_unknown_outcome_do_not_fabricate_evidence(self):
        fb = extract([call(0, "set_gripper")], [message("Gripper()")])
        self.assertIsNone(fb["printed_records"][0]["event_index"])
        with self.assertRaisesRegex(ValueError, "unknown env_steps"):
            extract(result=outcome(success=None, audited=False, steps={"private": "not a step"}))


if __name__ == "__main__":
    unittest.main()
