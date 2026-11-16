import copy
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

from repro.agent_evaluation_campaign.design import build_cases, batches, validate_cases, PANEL_COUNTS
from repro.agent_evaluation_campaign.calibration_audit import audit
from repro.agent_evaluation_panels.attenuation import specification, transform
from repro.agent_evaluation_panels.calibrate import select
from repro.agent_evaluation.transport import encode
from repro.paired.suite import TASKS
from repro.agent_evaluation_campaign import runner


class DesignTests(unittest.TestCase):
    def test_full_matrix_is_paired_and_repeats_are_not_extra_scenes(self):
        seeds = list(range(900000, 900010))  # Metadata only; never instantiate these scenes.
        cases = build_cases(seeds, .5)
        self.assertEqual(Counter(c["panel"] for c in cases), PANEL_COUNTS)
        self.assertEqual(len({(c["task"], c["seed"]) for c in cases}), 100)
        repeat_scenes = {(c["task"], c["seed"]) for c in cases if c["panel"] == "B3"}
        self.assertEqual(len(repeat_scenes), 20)
        for task, seed in repeat_scenes:
            for method in ("direct", "react", "cap", "codeact", "pyrua"):
                repetitions = [c["repetition"] for c in cases if c["panel"] in ("B0", "B3") and
                               (c["task"], c["seed"], c["method"], c["effort"]) == (task, seed, method, "high")]
                self.assertEqual(sorted(repetitions), [0, 1, 2])
        self.assertEqual(cases, build_cases(seeds, .5))

    def test_order_is_balanced_and_batches_preserve_whole_scene_blocks(self):
        cases = build_cases(list(range(10)), .75)
        positions = defaultdict(Counter)
        for c in cases:
            positions[c["panel"], c["method"], c["effort"], c["repetition"]][c["serial_position"]] += 1
        for counts in positions.values():
            self.assertLessEqual(max(counts.values()) - min(counts.values()), 1)
        batch_rows = batches(cases)
        self.assertEqual([i for b in batch_rows for i in b["indices"]], list(range(2700)))
        block_owner = {}
        for batch in batch_rows:
            for i in batch["indices"]:
                c = cases[i]
                key = c["panel"], c["scene_block"]
                self.assertEqual(block_owner.setdefault(key, batch["id"]), batch["id"])

    def test_missing_configuration_or_mismatched_condition_is_rejected(self):
        seeds = list(range(10))
        cases = build_cases(seeds, .5)
        with self.assertRaises(ValueError):
            validate_cases(cases[:-1], seeds, .5)
        changed = copy.deepcopy(cases)
        next(c for c in changed if c["panel"] == "B2")["attenuation_gain"] = .75
        with self.assertRaises(ValueError):
            validate_cases(changed, seeds, .5)


class CalibrationAuditTests(unittest.TestCase):
    def fixture(self, root):
        cases = [{"id": f"{task}_{seed}_{gain}", "task": task, "seed": seed, "gain": gain}
                 for task in TASKS for seed in (0, 1) for gain in (1., .75, .5)]
        plan = {"cases": cases}
        plan["sha256"] = hashlib.sha256(encode(plan)).hexdigest()
        (root / "protocol.json").write_bytes(encode(plan))
        rows = []
        for case in cases:
            folder = root / case["id"]
            episode = folder / "episode"
            episode.mkdir(parents=True)
            spec = specification(case["task"], case["gain"])
            requested = [.4] * spec["dimensions"]
            action = {"step": 0, "requested": requested, "applied": transform(requested, 0, spec).tolist(),
                      "window_active": case["gain"] != 1., "command_changed": case["gain"] != 1.}
            for name, value in (("attempt.json", case), ("actions.json", [action]),
                                ("final_state.json", [{"success": True, "step": 1}])):
                (episode / name).write_bytes(encode(value))
            result = {"case": case, "status": "completed", "model_requests": 0, "success": True,
                      "env_steps": 1, "intervention": spec, "changed_command_steps": int(case["gain"] != 1.),
                      "window_exposed_steps": int(case["gain"] != 1.),
                      "initial_scene_sha256": case["task"] + str(case["seed"]),
                      "initial_observation_sha256": "same", "trajectory_sha256": None, "initial_images": [],
                      "evidence_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in episode.iterdir()}}
            (episode / "result.json").write_bytes(encode(result))
            (folder / "process.json").write_bytes(encode({"exit_code": 0, "timed_out": False}))
            rows.append(result)
        summary = {"protocol_sha256": plan["sha256"], "attempts": 60, "rows": rows, "selection": select(rows)}
        (root / "summary.json").write_bytes(encode(summary))
        return summary

    def test_reconstructs_selection_and_rejects_resealed_wrong_physical_action(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            summary = self.fixture(root)
            self.assertEqual(audit(root / "protocol.json", root)["selection"]["selected_gain"], .5)
            result = next(r for r in summary["rows"] if r["case"]["gain"] == .5)
            episode = root / result["case"]["id"] / "episode"
            actions = json.loads((episode / "actions.json").read_bytes())
            actions[0]["applied"][0] = .4
            (episode / "actions.json").write_bytes(encode(actions))
            result["evidence_sha256"]["actions.json"] = hashlib.sha256((episode / "actions.json").read_bytes()).hexdigest()
            (episode / "result.json").write_bytes(encode(result))
            (root / "summary.json").write_bytes(encode(summary))
            with self.assertRaisesRegex(ValueError, "registered transform"):
                audit(root / "protocol.json", root)


@unittest.skipUnless(sys.platform == "linux", "production dispatcher uses Linux process ownership")
class DispatcherTests(unittest.TestCase):
    def plan(self):
        return {"sha256": "unit-protocol", "cases": [{"id": "case_0"}, {"id": "case_1"}],
                "batches": [{"id": "batch_000_B0", "indices": [0, 1], "max_dispatches": 3,
                             "max_total_reported_tokens": 9000, "reported_tokens_stop_after_episode": 3000,
                             "max_wall_s": 60, "outer_episode_deadline_s": 1}],
                "reported_campaign_tokens_stop_after_episode": 30000, "max_formal_client_requests": 200}

    def executor(self, calls, provider_failure=False):
        def execute(command, cwd, log, timeout):
            index = int(command[command.index("--index") + 1])
            calls.append(index)
            episode = Path(command[command.index("--out") + 1])
            request = episode / "requests/request_001"
            request.mkdir(parents=True)
            failed = provider_failure and index == 0
            record = {"usage": None if failed else {"total_tokens": 100}}
            for name in ("claim.json", "record.json"):
                (request / name).write_bytes(encode(record))
            result = {"status": "provider_error" if failed else "completed", "success": index == 1,
                      "provider_failed": failed, "host_error_type": None}
            (episode / "result.json").write_bytes(encode(result))
            Path(log).write_text("synthetic process receipt\n")
            return {"exit_code": 2 if failed else 0, "timed_out": False, "pid": 123, "wall_s": .01}
        return execute

    def test_task_failure_does_not_remove_next_case_or_repeat_completed_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            with patch.object(runner, "validate", return_value=self.plan()), patch.object(runner, "preflight"), \
                    patch.object(runner, "run_process", side_effect=self.executor(calls)):
                result = runner.run(Path(tmp) / "unused_protocol.json", Path(tmp) / "run", 0)
                self.assertTrue(result["batch_attempted_in_full"])
                self.assertFalse(result["rows"][0]["success"])
                self.assertEqual(calls, [0, 1])
                with self.assertRaisesRegex(ValueError, "already attempted"):
                    runner.run(Path(tmp) / "unused_protocol.json", Path(tmp) / "run", 0)
                self.assertEqual(calls, [0, 1])

    def test_infrastructure_resume_preserves_failed_attempt_and_unknown_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            root, protocol = Path(tmp) / "run", Path(tmp) / "unused_protocol.json"
            with patch.object(runner, "validate", return_value=self.plan()), patch.object(runner, "preflight"), \
                    patch.object(runner, "run_process", side_effect=self.executor(calls, provider_failure=True)):
                first = runner.run(protocol, root, 0)
                self.assertEqual(first["stop_reason"], "infrastructure")
                self.assertEqual(first["rows"][0]["accounting"]["unknown_usage_attempts"], 1)
                with self.assertRaisesRegex(ValueError, "acknowledge"):
                    runner.run(protocol, root, 0)
                second = runner.run(protocol, root, 0, acknowledge_infrastructure_stop=True)
                self.assertTrue(second["batch_attempted_in_full"])
                self.assertEqual(second["campaign_client_requests"], 2)
                self.assertEqual(second["campaign_known_tokens"], 100)
                self.assertEqual(calls, [0, 1])
                request = root / "batch_000_B0/case_0/episode/requests/request_001/record.json"
                request.write_bytes(encode({"usage": {"total_tokens": 90}}))
                with self.assertRaisesRegex(ValueError, "accounting changed"):
                    runner.history(root, self.plan()["batches"][0], self.plan())


if __name__ == "__main__":
    unittest.main()
