import types
import unittest

from repro.budget_pilot.episode import CompletionClock, configured_runtime


class Backend:
    def __init__(self):
        self.steps = 0
        self.actions = []

    def _step(self, action):
        self.steps += 1
        self.actions.append(action)
        return "unchanged_return"

    def solved(self):
        return self.steps >= 2

    def env_steps(self):
        return self.steps


class BudgetPilotTests(unittest.TestCase):
    def test_only_effort_changes_and_hooks_restore(self):
        for effort in ("high", "low"):
            received = []
            original_agent = lambda *a, **kw: received.append((a, kw)) or "result"
            original_boot = lambda: (Backend(), "options")
            runtime = types.SimpleNamespace(run_openai_agent=original_agent)
            host = types.SimpleNamespace(boot=original_boot)
            kwargs = {"model": "gpt-6-astra", "extra_body": {"reasoning_effort": "high"},
                      "max_tokens": 8192, "budget_s": 900, "retries": 0, "tool_choice": "required", "nudges": 0,
                      "transport": object(), "should_stop": object()}
            with configured_runtime(runtime, host, effort, CompletionClock()) as calls:
                self.assertEqual(runtime.run_openai_agent("native prompt", [], "native tools", **kwargs), "result")
                actual_args, actual = received[0]
                self.assertEqual(actual_args, ("native prompt", [], "native tools"))
                self.assertEqual(actual, {**kwargs, "extra_body": {"reasoning_effort": effort}})
                self.assertEqual(kwargs["extra_body"], {"reasoning_effort": "high"})
                self.assertEqual(len(calls), 1)
                with self.assertRaises(ValueError):
                    runtime.run_openai_agent(**kwargs)
            self.assertIs(runtime.run_openai_agent, original_agent)
            self.assertIs(host.boot, original_boot)

    def test_measurement_preserves_steps_and_returns(self):
        observed, plain = Backend(), Backend()
        clock = CompletionClock(clock=lambda: 12.0)
        clock.agent_start = 10.0
        clock.attach(observed)
        for action in ["move", "grasp", "release"]:
            self.assertEqual(observed._step(action), plain._step(action))
        self.assertEqual(observed.actions, plain.actions)
        self.assertEqual(observed.env_steps(), plain.env_steps())
        self.assertEqual(clock.first_success_step, 2)
        self.assertEqual(clock.result("NeedlePick")["environment_verdict_time_s"], 2)
        self.assertEqual(clock.result("ActiveTrack")["endpoint"], "fixed_horizon_survival")

    def test_exception_restores_original_runtime(self):
        def fail(*a, **kw):
            raise RuntimeError("synthetic")
        runtime = types.SimpleNamespace(run_openai_agent=fail)
        host = types.SimpleNamespace(boot=lambda: (Backend(), None))
        original_boot = host.boot
        with self.assertRaises(RuntimeError):
            with configured_runtime(runtime, host, "low", CompletionClock()):
                runtime.run_openai_agent(model="gpt-6-astra", extra_body={"reasoning_effort": "high"},
                                         max_tokens=8192, budget_s=900, retries=0)
        self.assertIs(runtime.run_openai_agent, fail)
        self.assertIs(host.boot, original_boot)


if __name__ == "__main__":
    unittest.main()
