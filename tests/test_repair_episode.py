"""Synthetic candidate/native-loop integration; no real robot or provider calls."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from repro.repair import episode
from repro.repair import identity
from repro.repair.candidate import candidate_hash
from repro.offline.identity import digest


class RepairEpisodeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fingerprint = {"initial_scene_sha256": "a" * 64,
            "initial_observation_sha256": "b" * 64, "initial_images": [],
            "trajectory_seed": None, "trajectory_sha256": None}
        self.policy = {"task": "NeedleReach", "source_cell_id": "NeedleReach_s0_cells",
            "source_pair_evidence": copy.deepcopy(self.fingerprint),
            "responses": [{"role": "assistant", "content": "untouched synthetic P0"}],
            "execution": {"online_budget_s": 600, "max_episode_steps": 50,
                "feedback": "pure", "images": "on-demand", "tool_choice": "required", "nudges": 0}}
        self.bundle = {"bundle_sha256": "c" * 64, "policies": {"NeedleReach": self.policy}}
        self.candidate = {"schema": "pyrua-surrol-repair-policy-v1", "task": "NeedleReach",
            "source_bundle_sha256": self.bundle["bundle_sha256"], "parent_policy_sha256": digest(self.policy),
            "cells": [{"title": "read", "code": "first = robo.state()"},
                      {"title": "read again", "code": "print(first)\nrobo.state()"}],
            "finish": {"status": "success", "summary": "Synthetic claim only"}}
        self.candidate["candidate_sha256"] = candidate_hash(self.candidate)
        self.implementation = {"schema": "synthetic-repair-implementation", "sources": "unchanged"}
        for patcher in (patch.object(episode, "verify_runtime"),
                        patch.object(episode, "verify_implementation", return_value=self.implementation)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def fake_host(self, *, boot_error=None, fingerprint=None):
        """Keep real native parser/toolkit; replace only simulated environment."""
        sys.path.insert(0, str(Path(__file__).parent))
        self.addCleanup(lambda: sys.path.remove(str(Path(__file__).parent)))
        from test_paired_runtime import FakeRobot
        import pyrualean.hosts as hosts
        from pyrualean.prompt import TaskCard
        robot = FakeRobot()
        robot._backend.close = lambda: None
        card = TaskCard(suite="surrol", task="NeedleReach", seed=0, task_language="synthetic",
                        object_names=[], max_env_steps=50, robot="surrol")
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        # Fake the host module itself so these tests do not require importing
        # PyBullet/SurRoL on a machine used only for artifact validation.
        host = types.ModuleType("pyrualean.hosts.surrol_native")
        class Cell:
            def __init__(self, *, task, seed, max_episode_steps):
                self.task, self.seed, self.budget = task, seed, max_episode_steps
            def with_budget(self):
                return self
        host.Cell = Cell
        host.boot = lambda cell, out: (robot._backend, [])
        host.dump_card = lambda backend, cell, out: card
        host.robot_cls_for = lambda task: lambda backend: robot
        module_name = "pyrualean.hosts.surrol_native"
        previous_module = sys.modules.get(module_name)
        sys.modules[module_name] = host
        def restore_host_module():
            if previous_module is None:
                sys.modules.pop(module_name, None)
            else:
                sys.modules[module_name] = previous_module
        stack.callback(restore_host_module)
        stack.enter_context(patch.object(hosts, "surrol_native", host, create=True))
        if boot_error is not None:
            stack.enter_context(patch.object(host, "boot", side_effect=boot_error))
        stack.enter_context(patch("repro.paired.scene.capture_initial_state",
            return_value=copy.deepcopy(self.fingerprint if fingerprint is None else fingerprint)))
        return robot

    def test_real_native_loop_records_cells_finish_zero_cost_and_unchanged_source(self):
        robot = self.fake_host()
        original = copy.deepcopy(self.bundle)
        out = self.root / "attempt"
        result = episode.execute(self.candidate, self.bundle, 0, out)
        self.assertIsNone(result["error"])
        self.assertEqual(result["status"], "completed")
        self.assertFalse(result["environment_success"])
        self.assertEqual(result["finish"]["status"], "success")
        self.assertEqual(result["recorded_responses_consumed"], 3)
        self.assertEqual(result["recorded_responses_available"], 3)
        self.assertEqual(result["interface_calls_executed"], 2)
        self.assertEqual(result["finish_calls_executed"], 1)
        self.assertEqual(result["primitive_calls"], 2)
        self.assertEqual(result["env_steps"], 0)
        self.assertEqual(result["native_dispatch"]["requests"], 3)
        self.assertEqual(result["native_dispatch"]["total_tokens"], 0)
        self.assertEqual([result[key] for key in ("evaluation_model_calls", "evaluation_tokens", "network_requests")], [0, 0, 0])
        self.assertIsNone(result["candidate_generation_cost"])
        self.assertEqual(result["offline_budget_s"], 120)
        self.assertTrue(result["protocol"]["requires_external_process_watchdog"])
        self.assertEqual(result["implementation_sha256"], digest(self.implementation))
        self.assertEqual(result["initial_scene_sha256"], self.fingerprint["initial_scene_sha256"])
        self.assertEqual(self.bundle, original)
        self.assertEqual(len(robot._ledger), 2)
        dispatch = [json.loads(line) for line in (out / "dispatch.jsonl").read_text(encoding="utf-8").splitlines()]
        responses = json.loads((out / "candidate_responses.json").read_text(encoding="utf-8"))
        self.assertEqual([row["index"] for row in dispatch], [1, 2, 3])
        self.assertEqual([row["source_response_sha256"] for row in dispatch], [digest(msg) for msg in responses])
        self.assertTrue(all(row["usage"]["total_tokens"] == 0 for row in dispatch))
        for filename in ("attempt.json", "candidate.json", "lineage.json", "implementation.json", "protocol.json", "validation.json",
                         "initial.json", "calls.jsonl", "tool_turns.json", "native_replay/messages.json",
                         "native_replay/openai_events.jsonl", "native_replay/generation.json"):
            self.assertTrue((out / filename).is_file(), filename)

    def test_seed_validation_refuses_bool_float_and_non_development_before_output(self):
        for seed in (-1, 40, 1000, True, 1.0, "1"):
            with self.subTest(seed=seed), self.assertRaisesRegex(ValueError, "integer development"):
                episode.execute(self.candidate, self.bundle, seed, self.root / "not-created")
        self.assertFalse((self.root / "not-created").exists())

    def test_second_generation_requires_complete_lineage_and_records_parent_type(self):
        self.fake_host()
        child = copy.deepcopy(self.candidate)
        child["parent_policy_sha256"] = self.candidate["candidate_sha256"]
        child["cells"][0]["title"] = "second-generation synthetic read"
        child["candidate_sha256"] = candidate_hash(child)
        out = self.root / "attempt"
        with self.assertRaises(ValueError):
            episode.execute(child, self.bundle, 0, out)
        self.assertFalse(out.exists())
        result = episode.execute(child, self.bundle, 0, out, ancestors=[self.candidate])
        self.assertIsNone(result["error"])
        self.assertEqual(result["parent_representation"], "candidate_policy")
        lineage = json.loads((out / "lineage.json").read_text(encoding="utf-8"))
        self.assertEqual(lineage["ancestors"], [self.candidate])
        self.assertEqual(lineage["root_policy_sha256"], digest(self.policy))
        self.assertEqual(result["lineage_sha256"], digest(lineage))

    def test_parent_or_source_mismatch_refused_before_output(self):
        for key in ("parent_policy_sha256", "source_bundle_sha256"):
            candidate = copy.deepcopy(self.candidate)
            candidate[key] = "d" * 64
            candidate["candidate_sha256"] = candidate_hash(candidate)
            with self.subTest(key=key), self.assertRaises(ValueError):
                episode.execute(candidate, self.bundle, 0, self.root / "not-created")
        self.assertFalse((self.root / "not-created").exists())

    def test_runtime_and_expected_implementation_drift_refuse_before_attempt(self):
        for symbol in ("verify_runtime", "verify_implementation"):
            with patch.object(episode, symbol, side_effect=ValueError("drifted")):
                with self.assertRaisesRegex(ValueError, "drifted"):
                    episode.execute(self.candidate, self.bundle, 0, self.root / "not-created",
                                    expected_implementation=self.implementation)
        self.assertFalse((self.root / "not-created").exists())

    def test_attempt_is_never_overwritten_including_boot_error(self):
        self.fake_host(boot_error=RuntimeError("synthetic boot failure"))
        out = self.root / "attempt"
        out.mkdir()
        (out / "process.json").write_text("{}", encoding="utf-8")
        (out / "process.log").write_text("", encoding="utf-8")
        result = episode.execute(self.candidate, self.bundle, 1, out)
        self.assertEqual(result["status"], "boot_error")
        self.assertIsNone(result["environment_success"])
        self.assertEqual(result["recorded_responses_consumed"], 0)
        self.assertEqual(result["error"]["type"], "RuntimeError")
        snapshot = {path.name: path.read_bytes() for path in out.iterdir() if path.is_file()}
        with self.assertRaises(FileExistsError):
            episode.execute(self.candidate, self.bundle, 1, out)
        self.assertEqual(snapshot, {path.name: path.read_bytes() for path in out.iterdir() if path.is_file()})

    def test_source_seed_fingerprint_mismatch_stops_before_any_dispatch(self):
        fingerprint = copy.deepcopy(self.fingerprint)
        fingerprint["initial_scene_sha256"] = "e" * 64
        self.fake_host(fingerprint=fingerprint)
        result = episode.execute(self.candidate, self.bundle, 0, self.root / "attempt")
        self.assertEqual(result["status"], "boot_error")
        self.assertEqual(result["recorded_responses_consumed"], 0)
        self.assertIn("initial state differs", result["error"]["message"])
        self.assertFalse((self.root / "attempt/workspace").exists())

    def test_active_track_pins_host_seed_and_retains_complete_trajectory_fingerprint(self):
        self.fake_host()
        policy = copy.deepcopy(self.policy)
        policy.update(task="ActiveTrack", source_cell_id="ActiveTrack_s0_cells")
        policy["execution"]["max_episode_steps"] = 500
        bundle = {"bundle_sha256": "c" * 64, "policies": {"ActiveTrack": policy}}
        candidate = copy.deepcopy(self.candidate)
        candidate.update(task="ActiveTrack", parent_policy_sha256=digest(policy))
        candidate["candidate_sha256"] = candidate_hash(candidate)
        fingerprint = dict(self.fingerprint, trajectory_seed=7, trajectory_sha256="f" * 64)
        with patch("repro.paired.scene.pinned_rng", return_value=contextlib.nullcontext()) as pin, \
             patch("repro.paired.scene.capture_initial_state", return_value=fingerprint) as capture:
            result = episode.execute(candidate, bundle, 7, self.root / "attempt")
        self.assertIsNone(result["error"])
        pin.assert_called_once_with(7)
        self.assertEqual(capture.call_args.kwargs["trajectory_seed"], 7)
        self.assertEqual(result["trajectory_seed"], 7)
        self.assertEqual(result["trajectory_sha256"], "f" * 64)
        self.assertEqual(result["max_episode_steps"], 500)

    def test_python_failure_uses_native_feedback_and_does_not_drop_later_responses(self):
        self.fake_host()
        candidate = copy.deepcopy(self.candidate)
        candidate["cells"][0]["code"] = "raise ValueError('synthetic failure')"
        candidate["cells"][1]["code"] = "robo.state()"
        candidate["candidate_sha256"] = candidate_hash(candidate)
        result = episode.execute(candidate, self.bundle, 1, self.root / "attempt")
        self.assertIsNone(result["error"])
        self.assertEqual(result["recorded_responses_consumed"], 3)
        self.assertEqual(result["primitive_calls"], 1)
        self.assertFalse(result["environment_success"])
        messages = json.loads((self.root / "attempt/native_replay/messages.json").read_text(encoding="utf-8"))
        feedback = [message for message in messages if message["role"] == "tool"]
        self.assertIn("ValueError: synthetic failure", feedback[0]["content"])

    def test_cli_default_only_validates_without_creating_output(self):
        candidate_path, bundle_path = self.root / "candidate.json", self.root / "bundle.json"
        candidate_path.write_text(json.dumps(self.candidate), encoding="utf-8")
        bundle_path.write_text(json.dumps(self.bundle), encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.object(episode, "execute") as execute:
            code = episode.main(["--candidate", str(candidate_path), "--bundle", str(bundle_path),
                                 "--seed", "1", "--out", str(self.root / "not-created")])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output.getvalue())["validated_only"])
        execute.assert_not_called()
        self.assertFalse((self.root / "not-created").exists())


class RepairIdentityTests(unittest.TestCase):
    def test_identity_covers_every_new_python_markdown_and_frozen_dependency(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / "repro/repair"
            package.mkdir(parents=True)
            (package / "identity.py").write_text("# fixture", encoding="utf-8")
            (package / "candidate.py").write_text("# first", encoding="utf-8")
            (package / "README.md").write_text("protocol", encoding="utf-8")
            (package / "result.json").write_text("{}", encoding="utf-8")
            dependencies = {"evaluator": "unchanged", "environment": "same", "source_auditor": "bound"}
            with patch.object(identity, "ROOT", root), patch.object(identity, "__file__", str(package / "identity.py")), \
                 patch.object(identity, "offline_identity", return_value=dependencies):
                first = identity.implementation_identity()
                self.assertEqual(len(first["repair_sources"]["files"]), 3)
                self.assertEqual(first["frozen_dependencies"], dependencies)
                self.assertEqual(identity.verify_implementation(first), first)
                (package / "candidate.py").write_text("# changed", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "drifted"):
                    identity.verify_implementation(first)
                second = identity.implementation_identity()
                self.assertNotEqual(first["repair_sources"]["sha256"], second["repair_sources"]["sha256"])
                second_digest = digest(second)
                dependencies["environment"] = "changed"
                self.assertNotEqual(second_digest, digest(identity.implementation_identity()))


if __name__ == "__main__":
    unittest.main()
