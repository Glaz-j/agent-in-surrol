"""Protocol tests; never call a model or boot a simulator."""
import json
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from repro.code_as_action import play_suite as suite


class SuiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.args = suite._parser().parse_args([
            "--runtime", "openai", "--model", "gpt-6-astra",
            "--base-url", "http://127.0.0.1:18317/v1", "--out", str(self.root / "suite"),
            "--reasoning", "high", "--openai-extra-body", '{"reasoning_effort":"high"}',
            "--openai-max-tokens", "8192", "--openai-nudges", "20",
            "--bimanual-budget-s", "1200", "--timeout-s", "1800",
        ])
        suite._validate_args(self.args)

    def tearDown(self):
        self.temp.cleanup()

    def manifest(self):
        with patch.object(suite, "_source_identity", return_value={"code": "abc"}), \
             patch.object(suite, "_git_head", return_value="commit"):
            return suite._prepare_manifest(self.args, ("NeedleReach", "NeedleRegrasp"), [0, 1])

    def result(self, task="NeedleReach", seed=0, success=True, status="completed"):
        return {
            "task": task, "seed": seed, "environment_success": success, "status": status,
            "model": self.args.model, "arm": "cells", "feedback": "rich", "images": "on-motion",
            "max_turns": 40, "timeout_s": suite._budget(task, self.args), "reasoning_effort": "high",
            "host": {"runtime": "openai"}, "generation": {"runtime": "openai", "total_tokens": 100},
        }

    def test_request_parameters_and_task_budget_reach_native_cli(self):
        command = suite._command("NeedleRegrasp", 3, self.root, self.args)
        options = dict(zip(command[3::2], command[4::2]))
        self.assertEqual(options["--budget-s"], "1200.0")
        self.assertEqual(options["--reasoning"], "high")
        self.assertEqual(json.loads(options["--openai-extra-body"]), {"reasoning_effort": "high"})
        self.assertEqual(options["--openai-max-tokens"], "8192")
        self.assertEqual(options["--openai-nudges"], "20")
        self.assertEqual(options["--feedback"], "rich")
        self.assertEqual(options["--images"], "on-motion")
        self.assertNotIn("OPENAI_API_KEY", " ".join(command))

    def test_missing_and_infrastructure_cells_remain_in_denominator(self):
        rows = [
            {"success": True, "category": "success", "attempted": True},
            {"success": False, "category": "policy_failure", "attempted": True},
            {"success": False, "category": "infrastructure_error", "attempted": True},
            {"success": None, "category": "pending"},
        ]
        summary = suite._summarise(rows)
        self.assertEqual(summary["native_sr"], .25)
        self.assertEqual(summary["completed"], 3)
        self.assertEqual(summary["completion_rate"], .75)
        self.assertEqual(summary["infrastructure_errors"], 1)
        self.assertEqual(summary["pending"], 1)
        self.assertFalse(summary["complete"])

    def test_successful_partial_run_cannot_claim_one_hundred_percent(self):
        manifest = self.manifest()
        self.assertEqual(len(manifest["cells"]), 4)
        episode = self.args.out / "NeedleReach_s0"
        episode.mkdir()
        suite._atomic_json(episode / "result.json", self.result())
        rows = suite._planned_rows(manifest, self.args.out)
        summary = suite._write_summary(rows, self.args.out)
        self.assertEqual(summary["native_sr"], .25)
        self.assertEqual(summary["missing_results"], 3)
        self.assertFalse(summary["complete"])

    def test_resume_rejects_changed_model_or_tampered_plan(self):
        manifest = self.manifest()
        self.args.resume = True
        self.assertEqual(self.manifest()["manifest_sha256"], manifest["manifest_sha256"])
        self.args.model = "another-model"
        with self.assertRaisesRegex(ValueError, "resume refused"):
            self.manifest()
        self.args.model = "gpt-6-astra"
        manifest["cells"].pop()
        suite._atomic_json(self.args.out / "manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.manifest()

    def test_existing_unmanifested_results_are_never_adopted(self):
        (self.args.out / "NeedleReach_s0").mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "without a manifest"):
            self.manifest()

    def test_resume_preserves_terminal_failures(self):
        manifest = self.manifest()
        self.args.manifest_sha256 = manifest["manifest_sha256"]
        self.args.resume = True
        episode = self.args.out / "NeedleReach_s0"
        episode.mkdir()
        suite._atomic_json(episode / "result.json", self.result(success=False))
        suite._atomic_json(episode / "suite-execution.json", {
            "manifest_sha256": self.args.manifest_sha256, "terminal": "exited", "exit_code": 0,
        })
        with patch.object(suite.subprocess, "Popen", side_effect=AssertionError("must not retry")):
            row = suite.run_one("NeedleReach", 0, self.args)
        self.assertFalse(row["success"])
        self.assertEqual(row["category"], "policy_failure")

    def test_missing_terminal_handle_is_not_treated_as_stopped(self):
        self.args.manifest_sha256 = self.manifest()["manifest_sha256"]
        self.args.resume = True
        (self.args.out / "NeedleReach_s0").mkdir()
        with self.assertRaisesRegex(ValueError, "inspect its process"):
            suite.run_one("NeedleReach", 0, self.args)

    def test_malformed_and_wrong_identity_results_are_infra_errors(self):
        episode = self.root / "NeedleReach_s0"
        episode.mkdir()
        (episode / "result.json").write_text('{"broken"', encoding="utf-8")
        row = suite._row("NeedleReach", 0, episode, self.root / "cell.log")
        self.assertEqual(row["category"], "infrastructure_error")
        self.assertIsNone(row["success"])
        suite._atomic_json(episode / "result.json", self.result(seed=7))
        self.assertEqual(suite._row("NeedleReach", 0, episode, self.root / "cell.log")["status"], "invalid_result")

    def test_validation_prevents_secret_or_request_identity_overrides(self):
        for body in ('{"api_key":"not-a-real-key"}', '{"model":"another-model"}'):
            self.args.openai_extra_body = body
            with self.assertRaises(ValueError):
                suite._validate_args(self.args)
        self.args.openai_extra_body = {}
        self.args.base_url = "http://user:secret@localhost/v1"
        with self.assertRaises(ValueError):
            suite._validate_args(self.args)

    def test_duplicate_or_empty_seed_plans_are_rejected(self):
        for value in ("0,0", "", "3-1"):
            with self.assertRaises(ValueError):
                suite._parse_seeds(value)

    def test_real_child_process_persists_terminal_record_and_resumes_without_reexecution(self):
        self.args.manifest_sha256 = self.manifest()["manifest_sha256"]
        fake_child = self.root / "fake_child.py"
        fake_child.write_text(
            "import json,sys\nfrom pathlib import Path\n"
            "out=Path(sys.argv[1])\n"
            "(out/'result.json').write_text(sys.argv[2],encoding='utf-8')\n"
            "(out/'openai_events.jsonl').write_text('{\\\"event\\\":1}\\n',encoding='utf-8')\n",
            encoding="utf-8",
        )
        episode = self.args.out / "NeedleReach_s0"
        command = [sys.executable, str(fake_child), str(episode), json.dumps(self.result())]
        with patch.object(suite, "_command", return_value=command):
            row = suite.run_one("NeedleReach", 0, self.args)
        self.assertTrue(row["success"])
        self.assertEqual(row["exit_code"], 0)
        self.assertTrue((episode / "suite-process.json").exists())
        self.assertTrue((episode / "suite-execution.json").exists())
        self.assertTrue((episode / "openai_events.jsonl.gz").exists())
        self.assertFalse((episode / "openai_events.jsonl").exists())
        self.args.resume = True
        with patch.object(suite.subprocess, "Popen", side_effect=AssertionError("duplicate run")):
            self.assertTrue(suite.run_one("NeedleReach", 0, self.args)["success"])

    def test_live_suite_lock_prevents_another_process_from_replacing_manifest(self):
        self.args.out.mkdir(parents=True)
        marker = self.args.out / "manifest.json"
        marker.write_text('{"sentinel":1}', encoding="utf-8")
        with suite._suite_lock(self.args.out):
            proc = subprocess.run([
                sys.executable, "-m", "repro.code_as_action.play_suite",
                "--out", str(self.args.out), "--tasks", "NeedleReach",
            ], cwd=suite.REPO_ROOT, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("another runner", proc.stderr)
        self.assertEqual(json.loads(marker.read_text(encoding="utf-8")), {"sentinel": 1})


if __name__ == "__main__":
    unittest.main()
