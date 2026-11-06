"""Host-only trajectory and prompt correctness, without provider access."""
import json
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from repro.paired.scene import capture_initial_state, pinned_rng, sha256
from repro.paired.corrections import OLD_CARD, OLD_KNOWLEDGE, NEW_KNOWLEDGE, correct_prompt_sources
from repro.paired.runtime import ModelReplyBudget, paired_prompts
import numpy as np


class SceneTests(unittest.TestCase):
    def test_malformed_model_reply_uses_a_scored_exit_code(self):
        from repro.paired import episode
        result = {"task": "NeedleReach", "seed": 0, "interface": "cells", "fake": True,
                  "status": "malformed", "environment_success": False}
        with patch.object(episode, "run_episode", return_value=result), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(episode.main(["--task", "NeedleReach", "--interface", "cells",
                                           "--out", "unused", "--fake"]), 0)

    def test_pin_redirects_none_preserves_explicit_seed_and_restores_on_error(self):
        original = np.random.seed
        with self.assertRaisesRegex(RuntimeError, "test"):
            with pinned_rng(13):
                np.random.seed(None)
                first = np.random.rand(6)
                np.random.seed(13)
                np.testing.assert_array_equal(first, np.random.rand(6))
                np.random.seed(7)
                explicit = np.random.rand(6)
                original(7)
                np.testing.assert_array_equal(explicit, np.random.rand(6))
                raise RuntimeError("test")
        self.assertIs(np.random.seed, original)

    def test_full_trajectory_and_scene_audits_detect_hidden_future_change(self):
        trajectory = SimpleNamespace(workspace_limits=np.zeros((3, 2)),
            xi=np.arange(2000), yi=np.arange(2000), pts=np.ones((16, 2)), _step=5)
        backend = SimpleNamespace(env_steps=lambda: 0, _obs=np.arange(9),
            _inner=SimpleNamespace(traj=trajectory, _step=5, SCALING=1))
        with tempfile.TemporaryDirectory() as temporary, patch("pybullet.getNumBodies", return_value=0), \
             patch("pybullet.getNumConstraints", return_value=0), \
             patch("pybullet.getPhysicsEngineParameters", return_value={"fixedTimeStep": .001}):
            root = Path(temporary)
            before = capture_initial_state(backend, task="ActiveTrack", seed=0, trajectory_seed=0,
                                            images={}, out_dir=root / "first")
            trajectory.xi[1700] += 1
            after = capture_initial_state(backend, task="ActiveTrack", seed=0, trajectory_seed=0,
                                           images={}, out_dir=root / "second")
            self.assertEqual(before["initial_scene_sha256"], after["initial_scene_sha256"])
            self.assertNotEqual(before["trajectory_sha256"], after["trajectory_sha256"])
            data = json.loads((root / "first/trajectory.json").read_text())
            self.assertEqual(len(data["xi"]), 2000)
            self.assertEqual(before["trajectory_sha256"], sha256(data))
            self.assertEqual(before["initial_observation_sha256"], sha256(list(range(9))))

    def test_bipeg_text_corrections_are_symmetric_and_fail_on_source_drift(self):
        from pyrualean.prompt import TaskCard
        from pyrualean.robots import get_adapter
        card = TaskCard(task="BiPegTransfer", robot="surrol", facts={"success means": OLD_CARD},
                        max_env_steps=50, suite="surrol", seed=0, task_language="Transfer", object_names=["block"])
        corrected, knowledge, details = correct_prompt_sources(card, OLD_KNOWLEDGE)
        self.assertEqual(knowledge, NEW_KNOWLEDGE)
        self.assertEqual(len(details["applied"]), 2)
        self.assertEqual(card.facts["success means"], OLD_CARD)
        self.assertNotEqual(corrected.facts["success means"], OLD_CARD)
        prompts, _ = paired_prompts(card, get_adapter("surrol"), budget_s=1200,
            model_reply_budget=40, max_decisions=None, feedback="pure", images="on-demand")
        for prompt in prompts.values():
            self.assertNotIn(OLD_CARD, prompt)
            self.assertNotIn(OLD_KNOWLEDGE, prompt)
            self.assertIn(NEW_KNOWLEDGE, prompt)
            self.assertNotIn("initial_scene_sha256", prompt)
            self.assertNotIn("trajectory_seed", prompt)
        with self.assertRaisesRegex(ValueError, "drifted"):
            correct_prompt_sources(card, "changed upstream knowledge")

    def test_returned_model_is_never_filled_from_requested_model(self):
        responses = iter([(429, {"model": "rate-limited-proxy"}),
                          (200, {"choices": [{}], "model": "actual-provider-snapshot"}),
                          (200, {"choices": [{}]})])
        budget = ModelReplyBudget(lambda *a: next(responses), 2)
        for _ in range(3):
            budget("url", {"model": "requested-routing-alias"}, 1)
        self.assertEqual(budget.http_attempts, 3)
        self.assertEqual(budget.successful_replies, 2)
        self.assertEqual([x["response_model"] for x in budget.response_models],
                         ["rate-limited-proxy", "actual-provider-snapshot", None])
        self.assertEqual([x["valid_reply"] for x in budget.response_models], [False, True, True])

    def test_transport_exception_is_an_attempt_without_a_model_reply(self):
        def raises(*args):
            raise TimeoutError("simulation")
        budget = ModelReplyBudget(raises, 1)
        with self.assertRaises(TimeoutError):
            budget("url", {}, 1)
        self.assertEqual(budget.http_attempts, 1)
        self.assertEqual(budget.successful_replies, 0)
        self.assertEqual(budget.response_models[0]["transport_error_type"], "TimeoutError")


if __name__ == "__main__":
    unittest.main()
