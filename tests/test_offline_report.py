"""Small synthetic archives only: no simulator, model client or runner imports."""
import copy
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from repro.offline import report


def write(path, value, lines=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in value) if lines else json.dumps(value, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")


class Archive:
    """Produce a self-contained evidence shape, never invoke production code."""
    def __init__(self, root, task="NeedleReach", seeds=(0, 1), responses=None):
        self.root, self.task = root, task
        self.responses = responses if responses is not None else [self.assistant("python", '{"code":"robo.move(3)"}', "move"),
            self.assistant("finish", '{"status":"success"}', "finish")]
        self.bundle = self.make_bundle()
        config = dict(offline_budget_s=120, outer_grace_s=30, development_only=True, jobs=1, scheduling="task_seed_serial")
        self.manifest = {"schema": "pyrua-surrol-offline-suite-v1", "identity": {
            "config": config, "implementation": self.bundle["implementation"], "planned_cells": [
                dict(cell_id=f"{task}_s{seed}", task=task, seed=seed, source_cell_id=f"{task}_s0_cells",
                     development_stratum="seen_source_seed" if seed == 0 else "other_development_seed",
                     max_episode_steps=500 if task == "ActiveTrack" else 50, offline_budget_s=120, outer_timeout_s=150)
                for seed in seeds]}}
        self.seal()
        for cell in self.manifest["identity"]["planned_cells"]:
            self.episode(cell)

    @staticmethod
    def assistant(name, arguments, call_id):
        return {"role": "assistant", "content": None, "tool_calls": [
            {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}]}

    @staticmethod
    def initial(task, seed):
        scene = {"task": task, "seed": seed, "bodies": [1]}
        observation = {"position": [seed, 0.5, 1]}
        trajectory = {"trajectory_seed": seed, "pts": [[0, seed], [1, seed + 1]]} if task == "ActiveTrack" else None
        hashes = dict(initial_scene_sha256=report.digest(scene), initial_observation_sha256=report.digest(observation),
                      trajectory_sha256=report.digest(trajectory) if trajectory is not None else None,
                      initial_images=[{"name": "view", "sha256": report.hashlib.sha256(b"synthetic-pixels").hexdigest()}])
        return scene, observation, trajectory, hashes

    def make_bundle(self):
        plan, rows, policies = [], [], {}
        for task in report.TASKS:
            for arm in ("cells", "primitive_tools"):
                cell_id = f"{task}_s0_{arm}"
                plan.append(dict(cell_id=cell_id, task=task, seed=0, interface=arm,
                                 max_episode_steps=500 if task == "ActiveTrack" else 50,
                                 budget_s=1200 if task in ("NeedleRegrasp", "BiPegTransfer") else 600))
                tokens = dict(input_tokens=10, output_tokens=2, total_tokens=12, cached_input_tokens=0, reasoning_output_tokens=0)
                counts = dict(http_attempts=len(self.responses), successful_model_replies=len(self.responses))
                pair = self.initial(task, 0)[-1]
                row = dict(cell_id=cell_id, task=task, seed=0, interface=arm, valid=True,
                           success=False, status="completed", tokens=tokens, counts=counts,
                           evidence_sha256={"runtime/messages.json": "synthetic-source-file-hash"}, pair_evidence=pair)
                rows.append(row)
                if arm == "cells":
                    policies[task] = dict(task=task, source_seed=0, source_cell_id=cell_id, source_status="completed",
                        source_environment_success=False, source_evidence_sha256=row["evidence_sha256"],
                        source_pair_evidence=pair, responses=copy.deepcopy(self.responses),
                        response_sequence_sha256=report.digest(self.responses),
                        source_message_sha256=[report.digest({"role": "user", "content": "source"})]
                                               + [report.digest(m) for m in self.responses],
                        source_code_sha256={}, source_development_cost=dict(tokens=tokens, counts=counts, cost_usd=None),
                        execution=dict(feedback="pure", images="on-demand", tool_choice="required", nudges=0,
                                       max_episode_steps=500 if task == "ActiveTrack" else 50, model_reply_budget=40,
                                       online_budget_s=1200 if task in ("NeedleRegrasp", "BiPegTransfer") else 600))
        source_manifest = {"schema": "pyrua-surrol-paired-suite-v1", "identity": {"config": {
            "fake": False, "feedback": "pure", "images": "on-demand", "model_reply_budget": 40,
            "budget_s": 600, "bimanual_budget_s": 1200, "tool_choice": "required", "nudges": 0}, "planned_cells": plan}}
        source_manifest["identity_sha256"] = report.digest(source_manifest["identity"])
        interfaces = {}
        for arm in ("cells", "primitive_tools"):
            chosen = [r for r in rows if r["interface"] == arm]
            interfaces[arm] = {kind: {key: sum(r[kind][key] for r in chosen) for key in chosen[0][kind]}
                               for kind in ("tokens", "counts")}
        checked = dict(fake=False, complete_valid=True, valid_episodes=20, verified_pairs=10,
                       manifest_sha256=source_manifest["identity_sha256"], interfaces=interfaces, episodes=rows)
        return dict(schema="pyrua-surrol-offline-bundle-v1", source_manifest=source_manifest, source_audit=checked,
                    source_audit_sha256=report.digest(checked), implementation={"synthetic": True}, source_suite="/absent/source",
                    source_status_counts={"completed": 10}, source_environment_successes=0, policies=policies,
                    source_development_cost=dict(selected_cells=interfaces["cells"], full_pilot_by_interface=interfaces, cost_usd=None))

    def seal(self):
        self.bundle["bundle_sha256"] = report.digest({k: v for k, v in self.bundle.items() if k != "bundle_sha256"})
        write(self.root / "source_bundle.json", self.bundle)
        self.manifest["identity"].update(bundle_sha256=self.bundle["bundle_sha256"],
                                         bundle_file_sha256=report.file_hash(self.root / "source_bundle.json"))
        self.manifest["identity_sha256"] = report.digest(self.manifest["identity"])
        write(self.root / "manifest.json", self.manifest)

    def episode(self, cell, *, consumed=None, steps=3, success=False, status="completed", finish=True):
        folder = self.root / cell["cell_id"]
        policy = self.bundle["policies"][cell["task"]]
        responses = policy["responses"][:consumed]
        consumed = len(responses)
        protocol = dict(schema="pyrua-surrol-offline-protocol-v1", task=cell["task"], seed=cell["seed"],
                        bundle_sha256=self.bundle["bundle_sha256"], response_sequence_sha256=policy["response_sequence_sha256"],
                        transport="in_memory_recorded_responses", model=report.MODEL, retries=0, max_turns=None, max_tokens=8192,
                        offline_budget_s=120, source_online_budget_s=600, max_episode_steps=cell["max_episode_steps"],
                        feedback="pure", images="on-demand", tool_choice="required", nudges=0)
        calls = [call for message in responses for call in message.get("tool_calls") or []]
        turns = [{"index": i, "tool": c["function"]["name"], "env_steps": steps if i == 0 else 0} for i, c in enumerate(calls)]
        generation = dict(status=status, model=report.MODEL, models=[report.MODEL], **{key: 0 for key in report.TOKENS},
                          requests=consumed, turns=len(turns), tool_calls=dict(report.Counter(c["function"]["name"] for c in calls)),
                          options={key: protocol[key] for key in ("model", "max_turns", "max_tokens", "tool_choice", "nudges", "retries")})
        scene, observation, trajectory, initial = self.initial(cell["task"], cell["seed"])
        for name, obj in (("scene", scene), ("observation", observation), ("trajectory", trajectory)):
            write(folder / f"host_diagnostics/{name}.json", obj)
        write(folder / "card.json", {"images": {"view": "C:\\old\\archive\\view.png"}})
        (folder / "card").mkdir(exist_ok=True)
        (folder / "card/view.png").write_bytes(b"synthetic-pixels")
        (folder / "native_replay/images").mkdir(parents=True, exist_ok=True)
        (folder / "native_replay/images/0.png").write_bytes(b"synthetic-pixels")
        (folder / "replay_prompt.txt").write_text("replay prompt", encoding="utf-8")
        messages = [{"role": "user", "content": [{"type": "text", "text": "replay prompt"}, {"type": "image_ref", "image_ref": "images/0.png"}]}]
        events = []
        for response in responses:
            events.extend([{"type": "request", "status_code": 200, "ok": True},
                           {"type": "assistant", "usage": {"prompt": 0, "completion": 0, "cached": 0, "reasoning": 0}}])
            messages.append(response)
            for call in response.get("tool_calls") or []:
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": "{}"})
                events.append({"type": "tool", "call_id": call["id"]})
        ledger = [{"index": 0, "stateful": True, "env_steps": steps, "tool": "move", "summary": {}, "ok": True}] if steps else []
        result = dict(schema="pyrua-surrol-offline-episode-v1", **{k: cell[k] for k in
            ("task", "seed", "source_cell_id", "development_stratum", "max_episode_steps", "offline_budget_s")},
            split="development", bundle_sha256=self.bundle["bundle_sha256"], response_sequence_sha256=policy["response_sequence_sha256"],
            source_development_cost_ref="bundle.source_development_cost", online_source_budget_s=600,
            evaluation_model_calls=0, evaluation_tokens=0, network_requests=0, protocol=protocol, native_dispatch=generation,
            status=status, error=None, environment_success=success, finish={"status": "success"} if finish else None,
            recorded_responses_available=len(policy["responses"]), recorded_responses_consumed=consumed,
            primitive_calls=len(ledger), stateful_primitive_calls=len(ledger), env_steps=steps,
            interface_calls_executed=sum(t["tool"] != "finish" for t in turns),
            finish_calls_executed=sum(t["tool"] == "finish" for t in turns), wall_s=1.5, **initial)
        execution = dict(cell_id=cell["cell_id"], manifest_sha256=self.manifest["identity_sha256"],
                         bundle_sha256=self.bundle["bundle_sha256"], exit_code=0, timed_out=False)
        for name, obj, lines in (("result.json", result, False), ("execution.json", execution, False),
                ("protocol.json", protocol, False), ("native_replay/generation.json", generation, False),
                ("native_replay/messages.json", messages, False), ("native_replay/openai_events.jsonl", events, True),
                ("tool_turns.json", turns, False), ("calls.jsonl", ledger, True),
                ("dispatch.jsonl", [{"index": i + 1, "source_response_sha256": report.digest(m),
                                     "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}
                                    for i, m in enumerate(responses)], True)):
            write(folder / name, obj, lines)
        return folder


class OfflineReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.archive = Archive(self.base / "suite")
        self.root = self.archive.root
        self.folder = self.root / "NeedleReach_s0"

    def mutate(self, path, change, *, lines=False):
        obj = report.read(path, lines=lines)
        change(obj)
        write(path, obj, lines)

    def invalid(self, fragment):
        audited = report.audit(self.root)
        self.assertFalse(audited["complete_valid"])
        self.assertTrue(any(fragment in error for row in audited["episodes"] for error in row["errors"]), audited)
        return audited

    def test_complete_failed_sources_cost_once_and_dispatch_is_not_api(self):
        audited = report.audit(self.root)
        self.assertTrue(audited["complete_valid"], audited)
        self.assertEqual(audited["planned_episodes"], 2)
        self.assertEqual(audited["source_development_cost"]["selected_cells"]["tokens"]["total_tokens"], 120)
        self.assertEqual(audited["evaluation_cost"]["model_calls"], 0)
        self.assertEqual(audited["evaluation_cost"]["verified_in_memory_dispatches"], 4)
        self.assertEqual(audited["strata"]["seen_source_seed"]["successes"], 0)
        self.assertEqual(audited["strata"]["other_development_seed"]["planned"], 1)
        self.assertTrue(all("source_development_cost" not in row for row in audited["episodes"]))

    def test_missing_result_keeps_denominator_and_cost_unknown(self):
        (self.folder / "result.json").unlink()
        audited = self.invalid("result.json")
        self.assertEqual(audited["planned_episodes"], 2)
        self.assertEqual(audited["terminal_episodes"], 2)
        self.assertIsNone(audited["episodes"][0]["success"])
        self.assertIsNone(audited["evaluation_cost"]["model_calls"])

    def test_outer_timeout_cannot_use_stale_success_result(self):
        self.mutate(self.folder / "execution.json", lambda o: o.update(timed_out=True, exit_code=-9))
        self.mutate(self.folder / "result.json", lambda o: o.update(environment_success=True))
        audited = self.invalid("outer timeout")
        self.assertEqual(audited["episodes"][0]["status"], "outer_timeout")
        self.assertIsNone(audited["episodes"][0]["success"])

    def test_finish_claim_and_native_status_do_not_override_backend(self):
        for status in ("completed", "timeout", "malformed"):
            with self.subTest(status=status):
                self.archive.episode(self.archive.manifest["identity"]["planned_cells"][0], status=status, success=False)
                audited = report.audit(self.root)
                self.assertTrue(audited["complete_valid"], audited)
                self.assertFalse(audited["episodes"][0]["success"])
                self.assertEqual(audited["episodes"][0]["status"], status)

    def test_unchanged_frozen_prefix_with_finish_is_allowed(self):
        responses = self.archive.responses + [Archive.assistant("python", '{"code":"never"}', "tail")]
        archive = Archive(self.base / "prefix", seeds=(0,), responses=responses)
        archive.episode(archive.manifest["identity"]["planned_cells"][0], consumed=2)
        self.assertTrue(report.audit(archive.root)["complete_valid"])
        archive.episode(archive.manifest["identity"]["planned_cells"][0], consumed=1, finish=False)
        audited = report.audit(archive.root)
        self.assertIn("unexplained truncation", str(audited["episodes"][0]["errors"]))

    def test_empty_policy_has_zero_dispatch_and_explicit_journals(self):
        archive = Archive(self.base / "empty", seeds=(0,), responses=[])
        archive.episode(archive.manifest["identity"]["planned_cells"][0], steps=0, finish=False)
        audited = report.audit(archive.root)
        self.assertTrue(audited["complete_valid"], audited)
        self.assertEqual(audited["evaluation_cost"]["verified_in_memory_dispatches"], 0)

    def test_response_text_and_dispatch_hash_mutations_are_rejected(self):
        self.mutate(self.folder / "native_replay/messages.json", lambda o: o[1].update(content="altered"))
        self.invalid("frozen prefix")
        self.archive.episode(self.archive.manifest["identity"]["planned_cells"][0])
        self.mutate(self.folder / "dispatch.jsonl", lambda o: o[0].update(source_response_sha256="changed"), lines=True)
        self.invalid("response hash")

    def test_tokens_model_and_protocol_mutations_are_rejected(self):
        mutations = [("result.json", lambda o: o.update(evaluation_tokens=1), False, "nonzero"),
                     ("dispatch.jsonl", lambda o: o[0]["usage"].update(total_tokens=1), True, "usage"),
                     ("native_replay/generation.json", lambda o: o.update(model="provider"), False, "generation differs"),
                     ("protocol.json", lambda o: o.update(transport="http"), False, "snapshot")]
        for name, change, lines, reason in mutations:
            with self.subTest(name=name):
                self.archive.episode(self.archive.manifest["identity"]["planned_cells"][0])
                self.mutate(self.folder / name, change, lines=lines)
                self.invalid(reason)

    def test_ledger_and_turn_steps_are_checked_independently(self):
        self.mutate(self.folder / "calls.jsonl", lambda o: o[0].update(env_steps=2), lines=True)
        self.invalid("ledger step")
        self.archive.episode(self.archive.manifest["identity"]["planned_cells"][0])
        self.mutate(self.folder / "tool_turns.json", lambda o: o[0].update(env_steps=2))
        self.invalid("turn step")

    def test_source_seed_scene_must_match_even_after_result_rehash(self):
        scene = {"different": "scene"}
        write(self.folder / "host_diagnostics/scene.json", scene)
        self.mutate(self.folder / "result.json", lambda o: o.update(initial_scene_sha256=report.digest(scene)))
        self.invalid("source-seed initial")

    def test_prompt_and_image_bytes_are_bound(self):
        self.mutate(self.folder / "native_replay/messages.json", lambda o: o[0]["content"][0].update(text="hidden hint"))
        self.invalid("initial prompt")
        self.archive.episode(self.archive.manifest["identity"]["planned_cells"][0])
        (self.folder / "native_replay/images/0.png").write_bytes(b"different")
        self.invalid("initial image bytes")

    def test_active_track_is_survival_and_requires_full_horizon(self):
        archive = Archive(self.base / "track", task="ActiveTrack", seeds=(0,))
        cell = archive.manifest["identity"]["planned_cells"][0]
        archive.episode(cell, steps=500, success=True)
        audited = report.audit(archive.root)
        self.assertTrue(audited["complete_valid"], audited)
        self.assertEqual(audited["strata"]["seen_source_seed"]["goal_tasks"]["planned"], 0)
        self.assertEqual(audited["strata"]["seen_source_seed"]["active_track_survival"]["successes"], 1)
        archive.episode(cell, steps=499, success=True)
        self.assertIn("500-step", str(report.audit(archive.root)["episodes"][0]["errors"]))

    def test_resigned_bundle_cannot_omit_failed_source_or_fake_source(self):
        del self.archive.bundle["policies"]["NeedleReach"]
        self.archive.seal()
        with self.assertRaisesRegex(ValueError, "omitted a task"):
            report.audit(self.root)
        archive = Archive(self.base / "fake")
        archive.bundle["source_manifest"]["identity"]["config"]["fake"] = True
        archive.bundle["source_manifest"]["identity_sha256"] = report.digest(archive.bundle["source_manifest"]["identity"])
        archive.seal()
        with self.assertRaisesRegex(ValueError, "fake source"):
            report.audit(archive.root)

    def test_resigned_manifest_cannot_change_budget_horizon_or_use_heldout_seed(self):
        for key, value, reason in (("offline_budget_s", 999, "budget"), ("max_episode_steps", 100, "horizon"), ("seed", 40, "development seeds")):
            with self.subTest(key=key):
                archive = Archive(self.base / key)
                archive.manifest["identity"]["planned_cells"][0][key] = value
                archive.seal()
                with self.assertRaisesRegex(ValueError, reason):
                    report.audit(archive.root)

    def test_source_cost_totals_are_verified(self):
        # Shared objects make the two top-level snapshots agree; rows still prove this total wrong.
        self.archive.bundle["source_audit"]["interfaces"]["cells"]["tokens"]["total_tokens"] += 1
        self.archive.bundle["source_audit_sha256"] = report.digest(self.archive.bundle["source_audit"])
        self.archive.seal()
        with self.assertRaisesRegex(ValueError, "total mismatch"):
            report.audit(self.root)

    def test_resigned_bundle_cannot_drop_source_assistant_reply(self):
        policy = self.archive.bundle["policies"]["NeedleReach"]
        policy["responses"].pop(0)
        policy["response_sequence_sha256"] = report.digest(policy["responses"])
        self.archive.seal()
        with self.assertRaisesRegex(ValueError, "omitted source assistant"):
            report.audit(self.root)

    def test_resigned_policy_execution_is_bound_to_source_configuration(self):
        for key, value in (("feedback", "full"), ("images", "always"), ("model_reply_budget", 99),
                           ("online_budget_s", 1), ("max_episode_steps", 49), ("tool_choice", "auto"), ("nudges", 1)):
            with self.subTest(key=key):
                archive = Archive(self.base / ("source-" + key))
                archive.bundle["policies"]["NeedleReach"]["execution"][key] = value
                archive.seal()
                with self.assertRaisesRegex(ValueError, "source|policy execution"):
                    report.audit(archive.root)

    def test_source_pair_evidence_is_verified_independently_of_success_flag(self):
        rows = self.archive.bundle["source_audit"]["episodes"]
        rows[1]["pair_evidence"] = {**rows[1]["pair_evidence"], "initial_scene_sha256": "different"}
        self.archive.bundle["source_audit_sha256"] = report.digest(self.archive.bundle["source_audit"])
        self.archive.seal()
        with self.assertRaisesRegex(ValueError, "paired initial evidence"):
            report.audit(self.root)

    def test_active_track_quality_does_not_infer_mean_from_survival(self):
        archive = Archive(self.base / "quality", task="ActiveTrack", seeds=(0,))
        cell = archive.manifest["identity"]["planned_cells"][0]
        folder = archive.episode(cell, steps=500, success=True)
        quality = report.audit(archive.root)["strata"]["seen_source_seed"]["active_track_quality"][0]
        self.assertIsNone(quality["whole_episode_mean_px"])
        self.assertEqual(quality["status"], "no_track_measurements")
        self.mutate(folder / "calls.jsonl", lambda o: o[0].update(tool="track", kwargs={},
            summary={"steps_used": 500, "mean_px": 2.5, "worst_px": 8.0}), lines=True)
        quality = report.audit(archive.root)["strata"]["seen_source_seed"]["active_track_quality"][0]
        self.assertEqual(quality["whole_episode_mean_px"], 2.5)
        self.assertEqual(quality["track_covered_env_steps"], 500)

    def test_archive_can_move_and_cli_refuses_partial_as_final(self):
        moved = self.base / "moved"
        shutil.move(str(self.root), moved)
        self.assertTrue(report.audit(moved)["complete_valid"])
        (moved / "NeedleReach_s0/result.json").unlink()
        out = self.base / "report.json"
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            report.main(["--suite", str(moved), "--out", str(out)])
        self.assertFalse(out.exists())
        with redirect_stdout(io.StringIO()):
            report.main(["--suite", str(moved), "--out", str(out), "--allow-partial"])
        self.assertEqual(report.read(out)["planned_episodes"], 2)
        self.assertFalse(report.read(out)["complete_valid"])


if __name__ == "__main__":
    unittest.main()
