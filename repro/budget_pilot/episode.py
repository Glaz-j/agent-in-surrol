"""Reuse the unmodified native episode, changing only its effort configuration.

Hooks are scoped to one isolated process and restored on exit. The timing
observer reads the backend verdict after steps; it never informs the planner.
"""
from __future__ import annotations

import argparse
import contextlib
import functools
import json
import os
from pathlib import Path
import time


class CompletionClock:
    def __init__(self, clock=time.perf_counter):
        self.clock = clock
        self.agent_start = self.agent_end = self.first_success = None
        self.first_success_step = None

    def attach(self, backend):
        original_step = backend._step

        @functools.wraps(original_step)
        def step(*args, **kwargs):
            value = original_step(*args, **kwargs)
            if self.first_success is None and backend.solved():
                self.first_success = self.clock()
                self.first_success_step = backend.env_steps()
            return value

        backend._step = step

    def result(self, task):
        return {"environment_verdict_time_s": None if self.first_success is None or self.agent_start is None else self.first_success - self.agent_start,
                "protocol_return_time_s": None if self.agent_end is None or self.agent_start is None else self.agent_end - self.agent_start,
                "first_success_step": self.first_success_step,
                "endpoint": "fixed_horizon_survival" if task == "ActiveTrack" else "goal_completion",
                "clock": "perf_counter; environment verdict checked after each backend step",
                "observer_visible_to_planner": False}


@contextlib.contextmanager
def configured_runtime(runtime, host, effort, measurement):
    if effort not in ("high", "low"):
        raise ValueError("pilot supports fixed high/low only")
    original_agent, original_boot = runtime.run_openai_agent, host.boot
    invocations = []

    @functools.wraps(original_boot)
    def boot(*args, **kwargs):
        result = original_boot(*args, **kwargs)
        measurement.attach(result[0])
        return result

    @functools.wraps(original_agent)
    def agent(*args, **kwargs):
        if invocations or kwargs.get("model") != "gpt-6-astra" or kwargs.get("extra_body") != {"reasoning_effort": "high"}:
            raise ValueError("native entry configuration differs")
        if kwargs.get("max_tokens") != 8192 or kwargs.get("budget_s") != 900 or kwargs.get("retries") != 0:
            raise ValueError("native budget or retry configuration differs")
        adjusted = dict(kwargs, extra_body={"reasoning_effort": effort})
        invocations.append({"requested_effort": effort, "changed_fields": [] if effort == "high" else ["extra_body.reasoning_effort"]})
        measurement.agent_start = measurement.clock()
        try:
            return original_agent(*args, **adjusted)
        finally:
            measurement.agent_end = measurement.clock()

    runtime.run_openai_agent, host.boot = agent, boot
    try:
        yield invocations
    finally:
        runtime.run_openai_agent, host.boot = original_agent, original_boot


def main():
    from .study import validate, read, sha, write_new
    import repro.code_as_action
    from pyrualean import openai_runtime
    from pyrualean.hosts import surrol_native
    from repro.online_methods.episode import run_episode

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dispatch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    dispatch = read(args.dispatch)
    frozen = validate(dispatch["freeze"])
    case = dispatch["case"]
    if case not in frozen["cases"]:
        raise ValueError("case outside pilot")
    measurement = CompletionClock()
    with configured_runtime(openai_runtime, surrol_native, case["effort"], measurement) as invocations:
        result = run_episode(case, {"operating_policy": ""}, args.out,
                             base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ["OPENAI_API_KEY"])
    write_new(args.out.parent / "measurement.json", {**measurement.result(case["task"]),
              "configuration": invocations, "protocol_sha256": frozen["sha256"],
              "native_result_sha256": sha(args.out / "result.json")})
    return 0 if not result["infrastructure_failed"] and not result["provider_failed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
