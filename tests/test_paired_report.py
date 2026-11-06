"""Independent report mutations using tiny synthetic native-shaped artifacts.

No simulator, provider, runner import, absolute fixture path, or large fixture is
required. These are audit tests, never observations about model performance.
"""
from __future__ import annotations

import base64
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import report_paired_suite as report


PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jf1kAAAAASUVORK5CYII="
)


def write(path, value, *, lines=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ("".join(json.dumps(row) + "\n" for row in value) if lines
            else json.dumps(value, ensure_ascii=False) + "\n")
    path.write_text(text, encoding="utf-8")


class PairedReportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "suite"
        self.make_suite()

    def tearDown(self):
        self.temporary.cleanup()

    def make_suite(self, *, task="NeedleReach", fake=True, images=False):
        self.config = dict(model="gpt-6-astra", fake=fake, correction_version="test-correction",
                           model_reply_budget=40, budget_s=600, bimanual_budget_s=1200,
                           outer_grace_s=60, feedback="pure", images="on-demand",
                           max_tokens=8192, reasoning="high")
        budget = 1200 if task in ("BiPegTransfer", "NeedleRegrasp") else 600
        self.cells = [dict(task=task, seed=0, interface=interface,
                           cell_id=f"{task}_s0_{interface}", trajectory_seed=0,
                           max_episode_steps=500 if task == "ActiveTrack" else 50,
                           budget_s=budget, outer_timeout_s=budget + 60)
                      for interface in ("cells", "primitive_tools")]
        self.manifest = dict(schema="pyrua-surrol-paired-suite-v1",
                             identity=dict(config=self.config, planned_cells=self.cells, sources={}))
        self.save_manifest()
        for cell in self.cells:
            self.make_episode(cell, fake=fake, images=images)

    def save_manifest(self):
        self.manifest["identity_sha256"] = report.sha(report.canonical(self.manifest["identity"]))
        write(self.root / "manifest.json", self.manifest)
        for cell in self.cells:
            write(self.root / cell["cell_id"] / "execution.json",
                  dict(cell_id=cell["cell_id"], manifest_sha256=self.manifest["identity_sha256"],
                       exit_code=0, timed_out=False, wall_s=1, pid=1))

    def make_episode(self, cell, *, fake, images):
        folder = self.root / cell["cell_id"]
        shared = "# Shared task scoring and termination\nSynthetic audit fixture."
        prompt = cell["interface"] + "\n\n" + shared
        schema = [{"name": "finish", "input_schema": {"type": "object"}}]
        initial_images = [{"name": "camera", "sha256": report.sha(PNG)}] if images else []
        protocol = dict(interface=cell["interface"], model=self.config["model"],
                        budget_s=cell["budget_s"], model_reply_budget=40, interface_call_ceiling=None,
                        feedback="pure", images="on-demand", max_tokens=8192, reasoning_effort="high",
                        tool_choice="required", nudges=0, common_context_sha256=report.sha(shared.encode()),
                        prompt_sha256=report.sha(prompt.encode()),
                        tool_schema_sha256=report.sha(json.dumps(schema, sort_keys=True).encode()))
        usage = None if fake else {"prompt_tokens": 11, "completion_tokens": 5,
                                  "prompt_tokens_details": {"cached_tokens": 2},
                                  "completion_tokens_details": {"reasoning_tokens": 1}}
        responses = [dict(attempt=1, status_code=200, valid_reply=True, usage=usage,
                          response_model="FAKE_NO_PROVIDER" if fake else self.config["model"])]
        tokens = dict(input_tokens=0 if fake else 11, output_tokens=0 if fake else 5,
                      cached_input_tokens=0 if fake else 2, reasoning_output_tokens=0 if fake else 1,
                      total_tokens=0 if fake else 16)
        accounting = dict(**tokens, environment_success=False, generation_status="completed", env_steps=0,
                          http_attempts=1, successful_model_replies=1, tool_calls_requested=1,
                          primitive_calls=0, stateful_primitive_calls=0, interface_calls_executed=0,
                          finish_calls_executed=1)
        generation = dict(**tokens, status="completed", requests=1, response_models=responses,
                          tool_calls={"finish": 1})
        call = dict(id="finish_1", type="function", function=dict(name="finish", arguments=json.dumps(
                    {"status": "stuck", "summary": "Synthetic fixture"})))
        initial_content = prompt
        if images:
            initial_content = [{"type": "text", "text": prompt},
                               {"type": "image_ref", "image_ref": "runtime/images/001_camera.png"}]
            (folder / "card").mkdir(exist_ok=True)
            (folder / "runtime/images").mkdir(parents=True, exist_ok=True)
            (folder / "card/camera.png").write_bytes(PNG)
            (folder / "runtime/images/001_camera.png").write_bytes(PNG)
        messages = [{"role": "user", "content": initial_content},
                    {"role": "assistant", "content": None, "tool_calls": [call]},
                    {"role": "tool", "tool_call_id": "finish_1", "content": "{\"ok\": true}"}]
        events = [{"type": "request", "status_code": 200, "ok": True},
                  {"type": "assistant", "usage": dict(prompt=tokens["input_tokens"],
                   completion=tokens["output_tokens"], cached=tokens["cached_input_tokens"],
                   reasoning=tokens["reasoning_output_tokens"])},
                  {"type": "tool", "call_id": "finish_1", "tool": "finish", "images": 0}]
        scene = {"task": cell["task"], "seed": 0, "bodies": []}
        observation = {"observation": [0]}
        trajectory = {"trajectory_seed": 0, "pts": [[0, 0], [1, 1]]} if cell["task"] == "ActiveTrack" else None
        result = dict(task=cell["task"], seed=0, interface=cell["interface"], fake=fake,
                      model=self.config["model"], correction_version=self.config["correction_version"],
                      environment_success=False, status="completed", error=None,
                      max_episode_steps=cell["max_episode_steps"], trajectory_seed=0 if trajectory else None,
                      initial_scene_sha256=report.sha(report.canonical(scene)),
                      initial_observation_sha256=report.sha(report.canonical(observation)),
                      trajectory_sha256=report.sha(report.canonical(trajectory)) if trajectory else None,
                      common_context_sha256=protocol["common_context_sha256"], initial_images=initial_images,
                      accounting=accounting, protocol=protocol, generation=generation)
        for name, data in (("scene", scene), ("observation", observation), ("trajectory", trajectory)):
            write(folder / "host_diagnostics" / (name + ".json"), data)
        write(folder / "card.json", {"images": {"camera": "card/camera.png"} if images else {}})
        write(folder / "runtime/tool_schema.json", schema)
        write(folder / "runtime/messages.json", messages)
        write(folder / "runtime/tool_turns.json", [{"index": 0, "tool": "finish", "env_steps": 0}])
        write(folder / "runtime/openai_events.jsonl", events, lines=True)
        write(folder / "runtime/calls.jsonl", [], lines=True)
        write(folder / "calls.jsonl", [], lines=True)
        (folder / "runtime/prompt.txt").write_bytes(prompt.encode("utf-8"))
        self.save_result(cell, result)

    def save_result(self, cell, result):
        folder = self.root / cell["cell_id"]
        write(folder / "result.json", result)
        for key in ("protocol", "accounting", "generation"):
            write(folder / "runtime" / (key + ".json"), result[key])
        write(folder / "runtime/responses.jsonl", result["generation"]["response_models"], lines=True)

    def result(self, index=0):
        return report.read(self.root / self.cells[index]["cell_id"] / "result.json")

    def episode(self, index=0):
        return report.audit_episode(self.root, self.cells[index], self.manifest)

    def assert_invalid(self, expected):
        row = self.episode()
        self.assertFalse(row["valid"])
        self.assertIn(expected, " ".join(row["errors"]))

    def test_fake_finished_pair_is_complete_without_a_model_measurement(self):
        audited = report.audit(self.root)
        self.assertTrue(audited["fake"])
        self.assertTrue(audited["complete_valid"])
        self.assertEqual(audited["verified_pairs"], 1)
        self.assertEqual(audited["interfaces"]["cells"]["successes"], 0)
        self.assertEqual(audited["interfaces"]["cells"]["tokens"]["total_tokens"], 0)

    def test_actual_prompt_mutation_is_rejected_even_when_prompt_file_is_unchanged(self):
        path = self.root / self.cells[0]["cell_id"] / "runtime/messages.json"
        messages = report.read(path)
        messages[0]["content"] = "PRIVATE DIAGNOSTIC OVERRIDE"
        write(path, messages)
        self.assert_invalid("actual initial transcript differs")

    def test_extra_user_instruction_is_rejected(self):
        path = self.root / self.cells[0]["cell_id"] / "runtime/messages.json"
        messages = report.read(path)
        messages.append({"role": "user", "content": "Try this private recovery hint."})
        write(path, messages)
        self.assert_invalid("extra user input")

    def test_initial_image_bytes_and_relocated_relative_refs(self):
        self.make_suite(images=True)
        moved = Path(self.temporary.name) / "relocated"
        shutil.copytree(self.root, moved)
        self.assertTrue(report.audit(moved)["complete_valid"])
        path = moved / self.cells[0]["cell_id"] / "runtime/images/001_camera.png"
        path.write_bytes(b"substituted pixels")
        row = report.audit_episode(moved, self.cells[0], self.manifest)
        self.assertFalse(row["valid"])
        self.assertIn("actual initial transcript differs", " ".join(row["errors"]))

    def test_declared_steps_require_ledger_and_tool_turn_evidence(self):
        result = self.result()
        result["accounting"]["env_steps"] = 17
        self.save_result(self.cells[0], result)
        self.assert_invalid("primitive ledger step sum differs")
        folder = self.root / self.cells[0]["cell_id"]
        record = {"index": 0, "stateful": True, "env_steps": 17}
        for name in ("calls.jsonl", "runtime/calls.jsonl"):
            write(folder / name, [record], lines=True)
        result["accounting"].update(primitive_calls=1, stateful_primitive_calls=1)
        self.save_result(self.cells[0], result)
        self.assert_invalid("tool turn step sum differs")

    def test_resigned_manifest_cannot_contradict_budget_horizon_or_timeout(self):
        for task, key, value, error in (
            ("BiPegTransfer", "budget_s", 600, "task budget"),
            ("ActiveTrack", "max_episode_steps", 50, "environment horizon"),
            ("NeedleReach", "outer_timeout_s", 10, "outer timeout"),
        ):
            with self.subTest(key=key):
                self.make_suite(task=task)
                self.cells[0][key] = value
                self.save_manifest()
                with self.assertRaisesRegex(ValueError, error):
                    report.audit(self.root)

    def test_timeout_and_malformed_are_valid_policy_outcomes_with_independent_success(self):
        for status, success in (("completed", False), ("timeout", False), ("timeout", True), ("malformed", False)):
            with self.subTest(status=status, success=success):
                result = self.result()
                result.update(status=status, environment_success=success)
                result["generation"]["status"] = status
                result["accounting"].update(generation_status=status, environment_success=success)
                self.save_result(self.cells[0], result)
                row = self.episode()
                self.assertTrue(row["valid"], row["errors"])
                self.assertIs(row["success"], success)
                self.assertEqual(row["status"], status)

    def test_finish_claim_does_not_override_backend_failure(self):
        path = self.root / self.cells[0]["cell_id"] / "runtime/messages.json"
        messages = report.read(path)
        messages[1]["tool_calls"][0]["function"]["arguments"] = '{"status":"ok","summary":"Success!"}'
        write(path, messages)
        self.assertTrue(self.episode()["valid"])
        self.assertFalse(self.episode()["success"])

    def test_active_track_success_requires_the_full_native_horizon(self):
        self.make_suite(task="ActiveTrack")
        result = self.result()
        result["environment_success"] = result["accounting"]["environment_success"] = True
        self.save_result(self.cells[0], result)
        self.assert_invalid("full survival horizon")

    def test_missing_or_wrong_provider_model_and_missing_usage_fail_independently(self):
        self.make_suite(fake=False)
        self.assertTrue(self.episode()["valid"])
        original = self.result()
        for model in (None, "another-provider-model"):
            with self.subTest(model=model):
                changed = copy.deepcopy(original)
                changed["generation"]["response_models"][0]["response_model"] = model
                self.save_result(self.cells[0], changed)
                self.assert_invalid("provider model")
        changed = copy.deepcopy(original)
        changed["generation"]["response_models"][0]["usage"] = None
        self.save_result(self.cells[0], changed)
        self.assert_invalid("missing provider usage")

    def test_token_tampering_is_detected_against_response_usage(self):
        self.make_suite(fake=False)
        result = self.result()
        result["accounting"]["input_tokens"] = result["generation"]["input_tokens"] = 999
        self.save_result(self.cells[0], result)
        self.assert_invalid("token totals disagree")

    def test_native_status_mismatch_and_outer_timeout_are_not_clean_results(self):
        result = self.result()
        result["generation"]["status"] = "timeout"
        self.save_result(self.cells[0], result)
        self.assert_invalid("termination records disagree")
        path = self.root / self.cells[0]["cell_id"] / "execution.json"
        execution = report.read(path)
        execution.update(timed_out=True, exit_code=-15)
        write(path, execution)
        self.assert_invalid("no clean terminal execution")

    def test_partial_keeps_planned_denominator_and_cli_refuses_final(self):
        (self.root / self.cells[1]["cell_id"] / "execution.json").unlink()
        audited = report.audit(self.root)
        self.assertFalse(audited["complete_valid"])
        self.assertEqual(audited["planned_episodes"], 2)
        self.assertEqual(audited["valid_episodes"], 1)
        output = Path(self.temporary.name) / "report.json"
        command = [sys.executable, str(Path(report.__file__).resolve()),
                   "--suite", str(self.root), "--out", str(output)]
        refused = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("refusing final report", refused.stderr)
        self.assertFalse(output.exists())
        allowed = subprocess.run(command + ["--allow-partial"], capture_output=True, text=True)
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertFalse(report.read(output)["complete_valid"])


if __name__ == "__main__":
    unittest.main()
