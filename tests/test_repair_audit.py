"""Synthetic archives and mutations only; no runner, API or simulator imports."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from repro.repair import audit


def checksum(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def write(path, value, lines=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(("\n".join(json.dumps(v, ensure_ascii=False) for v in value) if lines else
                     json.dumps(value, ensure_ascii=False, indent=2)) + "\n", encoding="utf-8")


def read(path, lines=False):
    text = path.read_text(encoding="utf-8")
    return [json.loads(v) for v in text.splitlines() if v] if lines else json.loads(text)


def mutate(path, callback, lines=False):
    value = read(path, lines)
    callback(value)
    write(path, value, lines)


def outer(folder, expected, exit_code=0, bootstrap=False):
    parent = folder if bootstrap else folder.parent
    execution = {"manifest_sha256": "a" * 64, "operation_id": "operation-1", "pid": 123,
                 "timed_out": False, "exit_code": exit_code, "wall_s": 2.0}
    if bootstrap:
        process = {"manifest_sha256": "a" * 64, "cell_id": "original", "outer_timeout_s": 150}
    else:
        spec = {"operation_id": "operation-1", "kind": "generation" if "context" in expected else "evaluation",
                "expected_sha256": checksum({k: v for k, v in expected.items() if k != "request_bytes"}),
                "command": ["python", "-m", "synthetic-never-executed"],
                "outer_timeout_s": 930 if "context" in expected else 150}
        if "context" in expected:
            spec["command"] += ["--base-url", "http://127.0.0.1:18317/v1"]
        process = {"manifest_sha256": "a" * 64, "spec_sha256": checksum(spec), "spec": spec}
    expected.update(execution=execution, process=process)
    write(parent / "execution.json", execution)
    write(parent / "process.json", process)


def policy(task, source, parent, code="s = robo.state()\nprint(s)"):
    result = {"schema": "pyrua-surrol-repair-policy-v1", "task": task,
              "source_bundle_sha256": source, "parent_policy_sha256": parent,
              "cells": [{"title": "observe", "code": code}],
              "finish": {"status": "success", "summary": "policy claim, not a backend verdict"}}
    return {**result, "candidate_sha256": checksum(result)}


def assistant(name, args, identity):
    return {"role": "assistant", "content": None, "tool_calls": [{"id": identity, "type": "function",
        "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False, sort_keys=True, separators=(",", ":"))}}]}


def responses(candidate):
    return [assistant("python", {"code": c["code"]}, f"repair_{candidate['candidate_sha256'][:16]}_{i:02d}")
            for i, c in enumerate(candidate["cells"], 1)] + [assistant("finish", candidate["finish"],
                f"repair_{candidate['candidate_sha256'][:16]}_{len(candidate['cells']) + 1:02d}")]


class Generation:
    def __init__(self, base, *, mode="valid", model="gpt-6-astra", usage=True):
        self.folder = base / "artifact"
        self.folder.mkdir(parents=True)
        self.candidate = policy("PegTransfer", "b" * 64, "c" * 64)
        context = {k: self.candidate[k] for k in ("task", "source_bundle_sha256", "parent_policy_sha256")}
        request = {"model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192,
            "tools": [copy.deepcopy(audit.SUBMIT_TOOL)], "tool_choice": {"type": "function", "function": {"name": "submit_candidate"}},
            "messages": [{"role": "user", "content": "Only public development feedback."}]}
        raw = json.dumps(request, ensure_ascii=False).encode()
        self.expected = {"context": context, "request_bytes": raw, "request_sha256": hashlib.sha256(raw).hexdigest(),
            "implementation_sha256": "d" * 64, "generator_source_sha256": "e" * 64,
            "model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192, "outer_timeout_s": 930,
            "transport_kind": "injected"}
        submission = {"diagnosis": "Use the public observation", "cells": self.candidate["cells"], "finish": self.candidate["finish"]}
        payload = {"id": "response-1", "model": model, "choices": [{"message": assistant("submit_candidate", submission, "submitted")}],
                   "usage": {"prompt_tokens": 17, "completion_tokens": 11, "total_tokens": 28}}
        if not usage:
            payload.pop("usage")
        if mode == "format":
            payload["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = "{broken"
        raw_response = json.dumps(payload, ensure_ascii=False).encode()
        normalized = {"input_tokens": 17, "output_tokens": 11, "total_tokens": 28,
                      "cached_input_tokens": None, "reasoning_output_tokens": None} if usage else None
        status = "valid_candidate" if mode == "valid" else "invalid_candidate" if mode == "format" else "http_error" if mode == "http" else "transport_error"
        if model != "gpt-6-astra" or not usage:
            status = "integrity_error"
        record = {"schema": "pyrua-surrol-repair-generation-v1", "status": status,
            "generator_source_sha256": "e" * 64, "context": context, "context_sha256": checksum(context),
            "request_sha256": self.expected["request_sha256"], "request_bytes": len(raw), "request_body_archived": True,
            "requested_model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192,
            "max_request_bytes": 128000, "max_response_bytes": 16777216, "automatic_retries": 0,
            "timeout_s": 900, "wall_s": 1.0, "http_attempts": 1, "http_status": 503 if mode == "http" else 200,
            "response_body_archived": True, "response_body_complete": True,
            "response_sha256": hashlib.sha256(raw_response).hexdigest(), "response_bytes": len(raw_response),
            "response_model": model, "provider_usage": payload.get("usage"), "tokens": normalized,
            "response_id": "response-1", "provider_request_ids": [], "transport_kind": "injected",
            "endpoint": "http://127.0.0.1:18317/v1/chat/completions",
            "provider_reply_received": mode != "http", "usable_candidate": status == "valid_candidate",
            "candidate_sha256": self.candidate["candidate_sha256"] if status == "valid_candidate" else None,
            "error_stage": "candidate_parse_or_validation" if mode == "format" else None}
        (self.folder / "request.body.json").write_bytes(raw)
        write(self.folder / "claim.json", {"request_sha256": self.expected["request_sha256"], "context_sha256": checksum(context)})
        if mode == "transport":
            record.update(response_body_archived=False, response_body_complete=False, response_sha256=None,
                          response_bytes=None, http_status=None, response_model=None, provider_usage=None,
                          tokens=None, provider_reply_received=False, error_stage="transport")
        else:
            (self.folder / "response.body").write_bytes(raw_response)
            write(self.folder / "response.metadata.json", {"status": record["http_status"],
                "body_sha256": record["response_sha256"], "body_bytes": len(raw_response), "safe_headers": []})
        if status == "valid_candidate":
            write(self.folder / "candidate.json", self.candidate)
            write(self.folder / "diagnosis.json", {"diagnosis": submission["diagnosis"]})
        write(self.folder / "result.json", record)
        outer(self.folder, self.expected, 0 if status == "valid_candidate" else 2)

    def audit(self):
        return audit.audit_generation(self.folder, self.expected)


class Episode:
    def __init__(self, base, *, task="PegTransfer", seed=4, bootstrap=False, success=False, steps=3, exception=None,
                 access=False, status="completed", ancestors=0, code="print(robo.state())",
                 implementation_checker=None, validation_checker="repair-static-v1"):
        self.folder = base / "artifact"
        self.folder.mkdir(parents=True)
        horizon = 500 if task == "ActiveTrack" else 50
        execution = dict(max_episode_steps=horizon, online_budget_s=1200, feedback="pure", images="on-demand", tool_choice="required", nudges=0)
        p0responses = [assistant("python", {"code": "print(robo.state())"}, "p0python"),
                       assistant("finish", {"status": "success", "summary": "original"}, "p0finish")]
        source = {"task": task, "source_cell_id": task + "_s0_cells", "responses": p0responses,
                  "response_sequence_sha256": checksum(p0responses), "execution": execution}
        parent = checksum(source)
        chain = []
        for _ in range(ancestors):
            ancestor = policy(task, "b" * 64, parent)
            chain.insert(0, ancestor)
            parent = ancestor["candidate_sha256"]
        candidate = policy(task, "b" * 64, parent, code=code)
        replies = p0responses if bootstrap else responses(candidate)
        scene = {"task": task, "seed": seed, "bodies": [], "constraints": []}
        observation = {"observation": [0, 1, 2], "desired_goal": [1, 2, 3]}
        trajectory = {"trajectory_seed": seed, "seed_none_redirected": True, "pts": [[0, 1], [2, 3]]} if task == "ActiveTrack" else None
        initial = {"initial_scene_sha256": checksum(scene), "initial_observation_sha256": checksum(observation),
                   "trajectory_sha256": checksum(trajectory) if trajectory else None, "initial_images": []}
        implementation = {"schema": "synthetic-only", "sources": {"executor": "f" * 64},
                          "frozen_dependencies": {"evaluator": "synthetic", "environment": "synthetic"}}
        if implementation_checker is not None:
            implementation["static_checker_version"] = implementation_checker
        self.expected = dict(kind="bootstrap" if bootstrap else "candidate", task=task, seed=seed, case_id="opaque_case",
            policy_sha256=checksum(source) if bootstrap else candidate["candidate_sha256"],
            environment_identity=checksum(implementation["frozen_dependencies"]),
            observation_identity=checksum({k: execution[k] for k in ("feedback", "images", "tool_choice", "nudges")}),
            initial_identity=checksum(initial), initial=initial,
            source_bundle_sha256="b" * 64, implementation=implementation, implementation_sha256=checksum(implementation),
            source_policy=source, candidate=None if bootstrap else candidate, ancestors=[] if bootstrap else chain,
            source_protocol_kind="offline" if bootstrap else "repair", max_episode_steps=horizon, offline_budget_s=120)
        representation = "candidate_policy" if chain else "unchanged_source_policy_object"
        lineage = dict(schema="pyrua-surrol-repair-lineage-v1", candidate_sha256=candidate["candidate_sha256"],
            source_bundle_sha256="b" * 64, root_policy_sha256=checksum(source), ancestors=chain,
            order="direct_parent_toward_P0", parent_representation=representation)
        protocol = dict(schema="pyrua-surrol-offline-protocol-v1" if bootstrap else "pyrua-surrol-repair-protocol-v1",
            task=task, seed=seed, response_sequence_sha256=checksum(replies), transport="in_memory_recorded_responses",
            model="IN_MEMORY_RECORDED_RESPONSES", retries=0, offline_budget_s=120, source_online_budget_s=1200,
            max_episode_steps=horizon, max_turns=None, max_tokens=8192, feedback="pure", images="on-demand", tool_choice="required", nudges=0)
        binding = dict(candidate_sha256=candidate["candidate_sha256"], source_bundle_sha256="b" * 64,
            parent_policy_sha256=parent, parent_representation=representation, lineage_sha256=checksum(lineage),
            implementation_sha256=checksum(implementation))
        protocol.update({"bundle_sha256": "b" * 64} if bootstrap else {**binding, "requires_external_process_watchdog": True})
        validation = dict(schema="pyrua-surrol-repair-static-check-v1", checker_version=validation_checker,
                          compile_passed=True, native_audit_flags=[], candidate_checks_passed=True)
        options = {k: protocol[k] for k in ("model", "max_turns", "max_tokens", "tool_choice", "nudges", "retries")}
        options.update(extra_body={}, temperature=None, image_max_side=0, images=0)
        generation = dict(status=status, model="IN_MEMORY_RECORDED_RESPONSES", models=["IN_MEMORY_RECORDED_RESPONSES"],
            input_tokens=0, output_tokens=0, total_tokens=0, cached_input_tokens=0, reasoning_output_tokens=0,
            requests=2, turns=2, tool_calls={"python": 1, "finish": 1}, options=options,
            runtime="openai", base_url="http://unused.invalid/v1", returncode={"completed": 0, "timeout": None, "malformed": 2}[status],
            messages=5, images_sent=0, request_profile=[0, 0], errors=[], compactions=0, max_turns_hit=False)
        finish_args = json.loads(replies[-1]["tool_calls"][0]["function"]["arguments"])
        finish = {**finish_args, "environment_terminated": success}
        result = dict(schema="pyrua-surrol-offline-episode-v1" if bootstrap else "pyrua-surrol-repair-episode-v1",
            task=task, seed=seed, split="development", development_stratum="seen_source_seed" if seed == 0 else "other_development_seed",
            source_cell_id=source["source_cell_id"], source_development_cost_ref="bundle.source_development_cost",
            response_sequence_sha256=checksum(replies), evaluation_model_calls=0, evaluation_tokens=0, network_requests=0,
            offline_budget_s=120, max_episode_steps=horizon, env_steps=steps, status=status, environment_success=success,
            error=None, finish=finish, native_dispatch=generation, protocol=protocol, validation=validation,
            recorded_responses_consumed=2, recorded_responses_available=2, primitive_calls=1,
            stateful_primitive_calls=1, interface_calls_executed=1, finish_calls_executed=1, wall_s=1.0, **initial)
        result.update(dict(bundle_sha256="b" * 64, online_source_budget_s=1200) if bootstrap else
                      dict(**binding, candidate_generation_cost=None, runtime_prompt_sha256=hashlib.sha256(b"public card").hexdigest()))
        messages = [{"role": "user", "content": "public card"}]
        events = []
        for i, response in enumerate(replies):
            call = response["tool_calls"][0]
            messages.append(response)
            content = {"cell": 1, "stdout": "", "stderr": "", "elapsed_s": 0.1} if i == 0 else {"ok": True, **finish}
            if i == 0 and exception:
                content["feedback"] = {"exception": exception}
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(content)})
            events.extend([{"type": "request", "status_code": 200, "ok": True, "attempt": 1, "messages": 1 + i * 2},
                {"type": "assistant", "tool_calls": [call["function"]["name"]],
                 "usage": {"prompt": 0, "completion": 0, "cached": 0, "reasoning": 0}},
                {"type": "tool", "tool": call["function"]["name"], "call_id": call["id"], "ok": True, "images": 0}])
        turns = [{"index": i, "tool": r["tool_calls"][0]["function"]["name"], "ok": True,
                  "env_steps": steps if i == 0 else 0, "sandbox_flags": ["private_access"] if access and i == 0 else []}
                 for i, r in enumerate(replies)]
        ledger = [{"index": 0, "tool": "move_to", "stateful": True, "env_steps": steps, "ok": True, "summary": {}}]
        objects = {"result.json": result, "initial.json": result, "protocol.json": protocol, "native_replay/generation.json": generation,
            "native_replay/messages.json": messages, "tool_turns.json": turns, "host_diagnostics/scene.json": scene,
            "host_diagnostics/observation.json": observation, "host_diagnostics/trajectory.json": trajectory, "card.json": {"images": {}}}
        if not bootstrap:
            objects.update({"candidate.json": candidate, "lineage.json": lineage, "implementation.json": implementation,
                "candidate_responses.json": replies, "validation.json": validation,
                "attempt.json": {"candidate_sha256": candidate["candidate_sha256"], "source_bundle_sha256": "b" * 64,
                                 "seed": seed, "implementation_sha256": checksum(implementation)}})
        for name, value in objects.items():
            write(self.folder / name, value)
        for name, value in {"calls.jsonl": ledger, "native_replay/openai_events.jsonl": events,
            "dispatch.jsonl": [{"index": i + 1, "source_response_sha256": checksum(r),
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}} for i, r in enumerate(replies)]}.items():
            write(self.folder / name, value, True)
        (self.folder / "replay_prompt.txt").write_text("public card", encoding="utf-8")
        if bootstrap:
            self.expected["cohort"] = "original_source0" if seed == 0 else "original_dev1_9" if seed < 10 else "original_headroom10_39"
        outer(self.folder, self.expected, bootstrap=bootstrap)
        if bootstrap:
            evidence = {name: hashlib.sha256((self.folder / name).read_bytes()).hexdigest() for name in objects}
            eligible = dict(valid=True, task=task, seed=seed, success=success, status=status, env_steps=steps,
                            initial_evidence=initial, evidence_sha256=evidence)
            self.expected.update(eligible_row=eligible, eligible_row_sha256=checksum(eligible))

    def audit(self):
        return audit.audit_episode(self.folder, self.expected)


class RepairAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def invalid(self, result, text):
        self.assertFalse(result["valid"], result)
        self.assertIn(text, " ".join(result["errors"]))
        return result

    def test_import_has_no_execution_dependency(self):
        code = "import sys; from repro.repair import audit; assert not any(n.startswith(('pyrualean', 'pybullet', 'httpx', 'repro.repair.generation', 'repro.repair.episode', 'repro.repair.candidate')) for n in sys.modules)"
        completed = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=10)
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_valid_generation_binds_original_submission_and_unknown_optional_usage(self):
        fixture = Generation(self.root / "gen")
        row = fixture.audit()
        self.assertTrue(row["valid"] and row["usable_candidate"], row)
        self.assertEqual(row["candidate"], fixture.candidate)
        self.assertEqual(row["tokens"]["total_tokens"], 28)
        self.assertIsNone(row["tokens"]["cached_input_tokens"])

    def test_generation_request_candidate_diagnosis_or_record_mutations(self):
        cases = [("request.body.json", lambda o: o["messages"][0].update(content="changed"), "frozen bytes"),
            ("candidate.json", lambda o: o["cells"][0].update(code="print('changed')"), "submitted arguments"),
            ("diagnosis.json", lambda o: o.update(diagnosis="rewritten"), "diagnosis differs"),
            ("result.json", lambda o: o["tokens"].update(total_tokens=999), "normalized provider usage"),
            ("result.json", lambda o: o.update(generator_source_sha256="f" * 64), "implementation differs")]
        for i, (name, change, reason) in enumerate(cases):
            with self.subTest(name=name):
                fixture = Generation(self.root / str(i))
                mutate(fixture.folder / name, change)
                self.invalid(fixture.audit(), reason)

    def test_no_original_response_means_no_usable_candidate(self):
        fixture = Generation(self.root / "gen")
        (fixture.folder / "response.body").unlink()
        row = self.invalid(fixture.audit(), "response.body")
        self.assertFalse(row["usable_candidate"])
        self.assertIsNone(row["tokens"])

    def test_format_transport_and_http_failures_keep_distinct_costs(self):
        for mode, kind, known in (("format", "format", True), ("transport", "transport", False), ("http", "http", True)):
            with self.subTest(mode=mode):
                row = Generation(self.root / mode, mode=mode).audit()
                self.assertTrue(row["valid"], row)
                self.assertEqual(row["failure_kind"], kind)
                self.assertEqual(row["cost_known"], known)
                self.assertFalse(row["usable_candidate"])
                if not known:
                    self.assertIsNone(row["tokens"])

    def test_wrong_model_or_usage_integrity_stops_even_when_candidate_syntax_valid(self):
        for i, kwargs in enumerate(({"model": "other-engine"}, {"usage": False})):
            fixture = Generation(self.root / str(i), **kwargs)
            row = self.invalid(fixture.audit(), "model differs" if i == 0 else "usage is missing")
            self.assertFalse(row["usable_candidate"])
            self.assertEqual(row["cost_known"], i == 0)

    def test_generation_outer_timeout_has_unknown_cost_despite_stale_response(self):
        fixture = Generation(self.root / "gen")
        fixture.expected["execution"].update(timed_out=True, exit_code=-9)
        write(fixture.folder.parent / "execution.json", fixture.expected["execution"])
        row = self.invalid(fixture.audit(), "outer timeout")
        self.assertEqual(row["status"], "outer_timeout")
        self.assertIsNone(row["tokens"])

    def test_duplicate_submission_or_rewritten_response_hash_rejected(self):
        fixture = Generation(self.root / "gen")
        mutate(fixture.folder / "response.body", lambda o: o["choices"][0]["message"]["tool_calls"].append(
            copy.deepcopy(o["choices"][0]["message"]["tool_calls"][0])))
        self.invalid(fixture.audit(), "checksum differ")

    def test_complete_episode_uses_backend_not_finish_and_preserves_lineage(self):
        for count in (0, 2):
            fixture = Episode(self.root / str(count), ancestors=count)
            row = fixture.audit()
            self.assertTrue(row["valid"], row)
            self.assertFalse(row["environment_success"])
            self.assertEqual(row["finish_status"], "success")
            self.assertEqual(row["recorded_dispatches"], 2)
            self.assertEqual(row["evaluation_model_calls"], 0)

    def test_static_checker_version_is_bound_to_frozen_implementation(self):
        for i, version in enumerate((None, "repair-static-v1", "repair-static-v2")):
            fixture = Episode(self.root / str(i), implementation_checker=version,
                              validation_checker=version or "repair-static-v1")
            self.assertTrue(fixture.audit()["valid"], fixture.audit())
        for i, (frozen, reported) in enumerate(((None, "repair-static-v2"),
                ("repair-static-v1", "repair-static-v2"),
                ("repair-static-v2", "repair-static-v1"),
                ("repair-static-v2", "repair-static-v3"))):
            fixture = Episode(self.root / ("mismatch-" + str(i)),
                              implementation_checker=frozen, validation_checker=reported)
            self.invalid(fixture.audit(), "static validation")
        fixture = Episode(self.root / "unknown", implementation_checker="repair-static-v3",
                          validation_checker="repair-static-v3")
        self.invalid(fixture.audit(), "unsupported frozen static checker version")

    def test_ordinary_python_exception_is_not_access_violation(self):
        fixture = Episode(self.root / "episode", success=True, exception="ValueError: failed substep")
        row = fixture.audit()
        self.assertTrue(row["valid"] and row["environment_success"], row)
        self.assertTrue(row["policy_exception"])
        self.assertFalse(row["policy_violation"])

    def test_native_sandbox_flags_and_rejection_are_access_violations(self):
        for i, kwargs in enumerate(({"access": True}, {"exception": "SandboxError: _backend may not be used by policy code; the cell was not run."})):
            row = Episode(self.root / str(i), success=True, **kwargs).audit()
            self.assertTrue(row["valid"] and row["environment_success"], row)
            self.assertTrue(row["policy_violation"])

    def test_static_private_access_is_distinct_from_compile_or_runtime_exception(self):
        row = Episode(self.root / "episode", code="print(robo._backend)").audit()
        self.assertTrue(row["valid"], row)
        self.assertTrue(row["access_violation"])
        self.assertFalse(row["policy_exception"])

    def test_missing_and_outer_timeout_cannot_invent_verdict_or_zero_api(self):
        for i in range(2):
            fixture = Episode(self.root / str(i), success=True)
            if i == 0:
                (fixture.folder / "result.json").unlink()
            else:
                fixture.expected["execution"].update(timed_out=True, exit_code=-9)
                write(fixture.folder.parent / "execution.json", fixture.expected["execution"])
            row = fixture.audit()
            self.assertFalse(row["valid"])
            self.assertIsNone(row["environment_success"])
            self.assertIsNone(row["evaluation_model_calls"])

    def test_artifact_self_resigning_cannot_change_frozen_initial_state(self):
        fixture = Episode(self.root / "episode")
        scene = read(fixture.folder / "host_diagnostics/scene.json")
        scene["bodies"] = [{"changed": True}]
        write(fixture.folder / "host_diagnostics/scene.json", scene)
        mutate(fixture.folder / "result.json", lambda o: o.update(initial_scene_sha256=checksum(scene)))
        self.invalid(fixture.audit(), "frozen bootstrap case")

    def test_protocol_source_lineage_and_implementation_mutations(self):
        cases = [("protocol.json", lambda o: o.update(images="on-motion"), "snapshot"),
            ("lineage.json", lambda o: o.update(ancestors=[]), "lineage artifact"),
            ("implementation.json", lambda o: o.update(extra="changed"), "implementation differs"),
            ("validation.json", lambda o: o.update(compile_passed=False), "static validation"),
            ("candidate_responses.json", lambda o: o.pop(), "replay sequence"),
            ("result.json", lambda o: o.update(evaluation_tokens=1), "nonzero evaluation")]
        for i, (name, change, reason) in enumerate(cases):
            fixture = Episode(self.root / str(i), ancestors=1)
            mutate(fixture.folder / name, change)
            self.invalid(fixture.audit(), reason)

    def test_messages_events_dispatch_and_step_counts_are_cross_checked(self):
        cases = [("native_replay/messages.json", lambda o: o[1].update(content="changed"), False, "assistant sequence"),
            ("native_replay/openai_events.jsonl", lambda o: o[1]["usage"].update(prompt=1), True, "token usage"),
            ("dispatch.jsonl", lambda o: o[0].update(source_response_sha256="0" * 64), True, "dispatch response"),
            ("calls.jsonl", lambda o: o[0].update(env_steps=2), True, "ledger step sum"),
            ("tool_turns.json", lambda o: o[0].update(env_steps=2), False, "turn step sum"),
            ("tool_turns.json", lambda o: o[0].update(ok=False), False, "turn status"),
            ("native_replay/messages.json", lambda o: o.__setitem__(slice(1, 3), [o[2], o[1]]), False, "ordering")]
        for i, (name, change, lines, reason) in enumerate(cases):
            fixture = Episode(self.root / str(i))
            mutate(fixture.folder / name, change, lines)
            self.invalid(fixture.audit(), reason)

    def test_native_timeout_and_malformed_keep_verified_backend_verdict(self):
        for status in ("timeout", "malformed"):
            row = Episode(self.root / status, status=status, success=True).audit()
            self.assertTrue(row["valid"] and row["environment_success"], row)
            self.assertEqual(row["native_status"], status)

    def test_active_track_is_survival_only_at_500_steps(self):
        short = Episode(self.root / "short", task="ActiveTrack", success=True, steps=499)
        self.invalid(short.audit(), "500 steps")
        full = Episode(self.root / "full", task="ActiveTrack", success=True, steps=500).audit()
        self.assertTrue(full["valid"], full)
        self.assertIn("tracking_quality", full)

    def test_bootstrap_original_evidence_is_audited_without_pseudo_bundle(self):
        for seed in (0, 4, 12):
            fixture = Episode(self.root / str(seed), bootstrap=True, seed=seed)
            row = fixture.audit()
            self.assertTrue(row["valid"], row)
            fixture.expected["cohort"] = "confirmation"
            self.invalid(fixture.audit(), "ineligible bootstrap")

    def test_bootstrap_raw_artifact_mutation_is_not_hidden_by_old_valid_row(self):
        fixture = Episode(self.root / "bootstrap", bootstrap=True)
        mutate(fixture.folder / "result.json", lambda o: o.update(environment_success=True))
        self.invalid(fixture.audit(), "eligible artifact changed")

    def test_process_identity_and_watchdog_must_match_frozen_expected(self):
        fixture = Episode(self.root / "episode")
        mutate(fixture.folder.parent / "process.json", lambda o: o["spec"]["command"].append("changed"))
        self.invalid(fixture.audit(), "launch intent")
        fixture = Generation(self.root / "gen")
        fixture.expected["context"]["parent_policy_sha256"] = "9" * 64
        self.invalid(fixture.audit(), "frozen expected contract")

    def test_complete_response_with_two_submissions_cannot_be_a_usable_candidate(self):
        fixture = Generation(self.root / "gen")
        payload = read(fixture.folder / "response.body")
        payload["choices"][0]["message"]["tool_calls"] *= 2
        write(fixture.folder / "response.body", payload)
        raw = (fixture.folder / "response.body").read_bytes()
        mutate(fixture.folder / "result.json", lambda o: o.update(response_bytes=len(raw), response_sha256=hashlib.sha256(raw).hexdigest()))
        mutate(fixture.folder / "response.metadata.json", lambda o: o.update(body_bytes=len(raw), body_sha256=hashlib.sha256(raw).hexdigest()))
        row = self.invalid(fixture.audit(), "invalid submission contradicts")
        self.assertTrue(row["cost_known"])
        self.assertFalse(row["usable_candidate"])

    def test_initial_card_and_native_image_bytes_are_bound_to_frozen_case(self):
        fixture = Episode(self.root / "episode")
        folder = fixture.folder
        for name in ("card/view.png", "native_replay/images/000_view.png"):
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(b"synthetic-image")
        image = [{"name": "view", "sha256": hashlib.sha256(b"synthetic-image").hexdigest()}]
        fixture.expected["initial"]["initial_images"] = image
        fixture.expected["initial_identity"] = checksum(fixture.expected["initial"])
        write(folder / "card.json", {"images": {"view": "/old/portable/view.png"}})
        for name in ("result.json", "initial.json"):
            mutate(folder / name, lambda o: o.update(initial_images=image))
        mutate(folder / "native_replay/messages.json", lambda o: o[0].update(content=[
            {"type": "text", "text": "public card"}, {"type": "image_ref", "image_ref": "images/000_view.png"}]))
        generation = read(folder / "native_replay/generation.json")
        generation["options"]["images"] = 1
        generation["images_sent"] = 1
        write(folder / "native_replay/generation.json", generation)
        mutate(folder / "result.json", lambda o: o.update(native_dispatch=generation))
        fixture.expected.pop("execution")
        fixture.expected.pop("process")
        outer(folder, fixture.expected)
        self.assertTrue(fixture.audit()["valid"], fixture.audit())
        (folder / "native_replay/images/000_view.png").write_bytes(b"changed-image")
        self.invalid(fixture.audit(), "initial images differ")

    def test_native_tool_image_envelope_and_file_must_be_complete(self):
        fixture = Episode(self.root / "episode")
        folder = fixture.folder
        messages = read(folder / "native_replay/messages.json")
        payload = json.loads(messages[2]["content"])
        payload["images"] = ["view"]
        messages[2]["content"] = json.dumps(payload)
        call_id = messages[2]["tool_call_id"]
        messages.insert(3, {"role": "user", "content": [
            {"type": "text", "text": f"Images returned by tool call {call_id} (view.png); they are not part of the text result."},
            {"type": "image_ref", "image_ref": "images/000_view.png"}]})
        write(folder / "native_replay/messages.json", messages)
        events = read(folder / "native_replay/openai_events.jsonl", True)
        events[2]["images"] = 1
        events[3]["messages"] = 4
        write(folder / "native_replay/openai_events.jsonl", events, True)
        generation = read(folder / "native_replay/generation.json")
        generation.update(images_sent=1, messages=6)
        write(folder / "native_replay/generation.json", generation)
        mutate(folder / "result.json", lambda o: o.update(native_dispatch=generation))
        path = folder / "native_replay/images/000_view.png"
        path.parent.mkdir()
        path.write_bytes(b"tool-image")
        self.assertTrue(fixture.audit()["valid"], fixture.audit())
        path.unlink()
        self.invalid(fixture.audit(), "000_view.png")

    def test_expected_environment_observation_formula_and_missing_eligible_are_rejected(self):
        for name in ("environment_identity", "observation_identity"):
            fixture = Episode(self.root / name)
            fixture.expected[name] = "9" * 64
            self.invalid(fixture.audit(), "identity does not bind")
        fixture = Episode(self.root / "bootstrap", bootstrap=True)
        fixture.expected["eligible_ref"] = {"cohort": "original_dev1_9"}
        self.invalid(fixture.audit(), "eligible_row")

    def test_allowed_constant_rng_seed_is_not_falsely_labelled_private_access(self):
        row = Episode(self.root / "episode", code="np.random.seed(0)\nprint(robo.state())").audit()
        self.assertTrue(row["valid"], row)
        self.assertFalse(row["policy_violation"])

    def test_non_json_http_error_retains_unknown_cost_but_200_is_protocol_stop(self):
        for status in (200, 429, 503):
            fixture = Generation(self.root / str(status), mode="http")
            body = b"<html>gateway unavailable</html>"
            (fixture.folder / "response.body").write_bytes(body)
            mutate(fixture.folder / "result.json", lambda o: o.update(
                status="integrity_error" if status == 200 else "http_error", http_status=status,
                response_bytes=len(body), response_sha256=hashlib.sha256(body).hexdigest(),
                error_stage="provider_json", response_model=None, response_id=None,
                tokens=None, provider_usage=None, provider_reply_received=status == 200))
            mutate(fixture.folder / "response.metadata.json", lambda o: o.update(
                status=status, body_bytes=len(body), body_sha256=hashlib.sha256(body).hexdigest()))
            row = fixture.audit()
            self.assertEqual(row["valid"], status != 200, row)
            self.assertEqual(row["failure_kind"], "protocol" if status == 200 else "http")
            self.assertIsNone(row["tokens"])
            self.assertFalse(row["usable_candidate"])

    def test_record_cannot_change_frozen_timeout_or_endpoint(self):
        for key, value in (("timeout_s", 1), ("endpoint", "http://unfrozen.invalid/v1/chat/completions")):
            fixture = Generation(self.root / key)
            mutate(fixture.folder / "result.json", lambda o: o.update({key: value}))
            self.invalid(fixture.audit(), "differs from frozen")


if __name__ == "__main__":
    unittest.main()
