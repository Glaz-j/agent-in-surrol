"""Detect an alarm online, execute a bounded helper, and resume the live program."""
import copy
from dataclasses import asdict
import json

from repro.adaptive.transport import ArbitrationTransport
from repro.adaptive.blocks import response
from repro.adaptive.monitor import retry_code, latest_motion
from repro.guarded.monitor import assess
from repro.offline.bundle import read, write_new
from repro.recovery.contract import helper_code, StepGuard
from repro.repair.generation import generate, SUBMIT_CANDIDATE_TOOL, TOOL_CHOICE
from .program import bank_entry

INSTRUCTION = """Submit a bounded local recovery helper, not a replacement task program.
Supply exactly one Python cell, with only imports and one top-level function recover(ctx).
Use the existing global robo. Do not call recover at module level. The host invokes it
with the current public states, last motion event and max_extra_steps. Across all
primitives use at most max_extra_steps (at most six), reserve two physical steps for
the original program, preserve terminal success, and return if no useful recovery
is available. The original unexecuted Python program then resumes, including its
state queries and computed targets. Do not call finish. Do not inspect files,
private attributes, environment variables, seeds or host metadata. The submission's
finish field is required metadata only. Retain the original robot API and horizon.
"""


class LibraryTransport(ArbitrationTransport):
    def __init__(self, responses, robo, recorder, *, method, out, task, bundle_sha, source_parent, **kwargs):
        super().__init__(responses, robo, recorder, method="fixed", out=out, **kwargs)
        self.method, self.task = method, task
        self.bundle_sha, self.source_parent = bundle_sha, source_parent
        self.entry = bank_entry(task, method)
        self.protocol_error = None
        self.guard = None
        self.helper_executions = []
        self.pending_helper = None
        if self.entry:
            write_new(self.out / "library_entry.json", self.entry)

    def close_helper(self):
        if self.guard is None:
            return
        guard = self.guard
        self.guard = None
        guard.__exit__(None, None, None)
        record = {**self.pending_helper, "stop_step": self.recorder.backend.env_steps(),
                  "trace_stop": len(self.recorder.primitives), "step_limit_exceeded": guard.exceeded}
        record["physical_steps"] = record["stop_step"] - record["start_step"]
        self.helper_executions.append(record)
        write_new(self.out / f"helper_{len(self.helper_executions):02d}.json", record)
        if guard.exceeded:
            self.protocol_error = "RecoveryStepLimit"

    def stopped(self):
        return bool(self.protocol_error) or super().stopped()

    def finish(self, success, reason):
        self.index = len(self.responses)
        return self._local({"role": "assistant", "content": None, "tool_calls": [{"id": "library_finish",
            "type": "function", "function": {"name": "finish", "arguments": json.dumps({
                "status": "success" if success else "failure", "summary": reason})}}]})

    def fresh_code(self, body, ctx, timeout_s):
        request = {"model": "gpt-6-astra", "reasoning_effort": "high", "max_tokens": 8192,
                   "stream": False, "n": 1, "tools": [SUBMIT_CANDIDATE_TOOL], "tool_choice": TOOL_CHOICE,
                   "messages": copy.deepcopy(body["messages"])}
        request["messages"].append({"role": "user", "content": INSTRUCTION + "\n" + json.dumps({
            "ctx": ctx, "unexecuted_program": self.responses[self.index:]}, ensure_ascii=False)})
        self.model_calls += 1
        folder = self.out / f"model_{self.model_calls:02d}"
        context = {"task": self.task, "source_bundle_sha256": self.bundle_sha, "parent_policy_sha256": self.source_parent}
        record = generate(json.dumps(request, ensure_ascii=False).encode(), context, folder,
                          transport=self.provider, api_key=self.key, base_url=self.base_url, timeout_s=timeout_s)
        self.model_records.append(record)
        self.wait_s += record["wall_s"]
        if record["status"] == "invalid_candidate":
            self.protocol_error = "InvalidHelperCandidate"
            return None
        if record["status"] != "valid_candidate":
            self.failed = True
            raise RuntimeError("fresh helper provider failure retained")
        candidate = read(folder / "candidate.json")
        try:
            return helper_code(candidate)
        except ValueError:
            self.protocol_error = "InvalidHelperSignature"
            return None

    def __call__(self, url, body, timeout_s):
        self.close_helper()
        if self.protocol_error:
            return self.finish(False, "Invalid recovery helper; no retry.")
        if self.stopped():
            raise RuntimeError("library runtime exhausted")
        events = self.recorder.primitives[self.cursor:]
        if self.method == "p0":
            row = {"action": "cached", "cached_index": self.index, "assessment": {"alarm": False, "reason": "fixed"}}
        else:
            states = [asdict(self.robo.state(arm)) for arm in range(self.robo.n_arms)]
            assessment = assess(events, states, progress=True, next_response=self.responses[self.index])
            self.cursor = len(self.recorder.primitives)
            row = {"action": "cached", "cached_index": self.index, "step": states[0]["step"], "assessment": assessment}
            if states[0]["success"] or states[0]["truncated"]:
                self._record({**row, "action": "finish"})
                return self.finish(states[0]["success"], "Backend terminal state.")
            maximum = max(0, min(6, states[0]["steps_left"] - 2))
            event = latest_motion(events)
            if assessment["alarm"] and event and maximum and self.local_retries < self.max_local_retries:
                ctx = {"states": states, "event": {"name": event["name"], "arguments": event["arguments"],
                    "outcome": event.get("returned", {}).get("log", {}).get("result", {})}, "max_extra_steps": maximum}
                code = None
                if self.method == "handwritten":
                    code = retry_code(events, states)
                else:
                    definition = self.fresh_code(body, ctx, timeout_s) if self.method == "fresh" else helper_code(self.entry["candidate"])
                    if definition is not None:
                        code = definition + "\nrecover(" + repr(ctx) + ")"
                if self.protocol_error:
                    self._record({**row, "action": "invalid_helper"})
                    return self.finish(False, "Invalid helper; no repair sample.")
                if code is not None:
                    self.local_retries += 1
                    self.pending_helper = {"index": self.local_retries, "start_step": self.recorder.backend.env_steps(),
                        "trace_start": len(self.recorder.primitives), "maximum": maximum, "ctx": ctx, "code": code,
                        "cached_index": self.index, "generation_ref": f"model_{self.model_calls:02d}" if self.method == "fresh" else None}
                    self.guard = StepGuard(self.recorder.backend, maximum)
                    self.guard.__enter__()
                    self._record({**row, "action": "local_retry", "code": code})
                    return self._local(response(code, f"library_helper_{self.local_retries}"))
        message = self.responses[self.index]
        self.index += 1
        self._record(row)
        return self._local(message)

    def accounting(self):
        self.close_helper()
        return {**super().accounting(), "helper_executions": self.helper_executions, "protocol_error": self.protocol_error}
