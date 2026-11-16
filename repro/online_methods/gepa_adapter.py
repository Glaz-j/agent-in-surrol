"""Official GEPA adapter boundary for real online episodes (no replay evaluator).

The caller supplies a fresh-episode executor. Tests use a deterministic fake
executor, explicitly not a robotics result. Import the pinned official GEPA
source before constructing evaluations; this module does not install packages.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Callable


class EvaluationBudgetExhausted(RuntimeError):
    pass


class InfrastructureFailure(RuntimeError):
    pass


def candidate_text(candidate: dict[str, str]) -> str:
    if set(candidate) != {"operating_policy"}:
        raise ValueError("only operating_policy can be optimized")
    text = candidate["operating_policy"]
    if not isinstance(text, str) or len(text) > 4096:
        raise ValueError("operating policy must be text of at most 4096 characters")
    return text


def attach_policy(native_prompt: str, candidate: dict[str, str]) -> str:
    text = candidate_text(candidate)
    return native_prompt if not text else native_prompt + "\n\n# Execution strategy\n" + text


def objective(result: dict) -> float:
    calls = result["model_calls"]
    if type(calls) is not int or not 0 <= calls <= 40:
        raise ValueError("model-call accounting outside native cap")
    if type(result["success"]) is not bool:
        raise ValueError("missing backend success observation")
    if result.get("provider_failed") or result.get("infrastructure_failed"):
        raise InfrastructureFailure("infrastructure outcome is not a candidate failure score")
    return 1.0 + .01 * (1 - calls / 40) if result["success"] else 0.0


def write_new(path: Path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


class OnlinePromptAdapter:
    """Serial adapter with a hard, persistent cap on new episode attempts.

    execute(case, candidate, folder) must perform one fresh online episode and
    return success/model_calls/provider_failed/public_trace plus artifact refs.
    The optimizer receives public trajectories and scalar outcomes, never seeds,
    evaluator state, result paths, or host diagnostics as reflection inputs.
    """

    propose_new_texts = None

    def __init__(self, execute: Callable, allowed_cases: list[dict], out: Path,
                 max_evaluations: int = 100):
        if type(max_evaluations) is not int or not 1 <= max_evaluations <= 100:
            raise ValueError("development evaluation cap must be in [1,100]")
        if len({case["id"] for case in allowed_cases}) != len(allowed_cases):
            raise ValueError("duplicate allowed cases")
        if any(case.get("split") not in ("train", "optimizer_validation") for case in allowed_cases):
            raise ValueError("screen/test cases cannot enter optimization")
        self.execute, self.allowed = execute, {c["id"]: dict(c) for c in allowed_cases}
        self.out, self.max_evaluations = Path(out), max_evaluations
        self.out.mkdir(parents=True, exist_ok=False)
        write_new(self.out / "adapter.json", {"schema": "gepa-online-adapter-v1", "max_evaluations": max_evaluations,
                                              "cases": allowed_cases, "reuse_evaluations": False})
        self.evaluations = 0

    def evaluate(self, batch, candidate, capture_traces=False):
        from gepa.core.adapter import EvaluationBatch

        text = candidate_text(candidate)
        for case in batch:
            if self.allowed.get(case["id"]) != case:
                raise ValueError("case outside allowed optimization partition")
        if self.evaluations + len(batch) > self.max_evaluations:
            raise EvaluationBudgetExhausted("whole batch exceeds remaining episode budget")
        outputs, scores, trajectories, objectives = [], [], [], []
        for case in batch:
            self.evaluations += 1
            folder = self.out / f"eval_{self.evaluations:04d}"
            folder.mkdir()
            write_new(folder / "attempt.json", {"case": case, "candidate": candidate,
                      "policy_sha256": hashlib.sha256(text.encode()).hexdigest()})
            try:
                result = self.execute(dict(case), dict(candidate), folder)
                write_new(folder / "result.json", result)
                score = objective(result)
            except BaseException as exc:
                write_new(folder / "failure.json", {"error_type": type(exc).__name__, "attempt_counted": True})
                raise
            outputs.append({k: result[k] for k in ("success", "model_calls")})
            scores.append(score)
            # Only the explicit public_trace field can enter reflection. The
            # real executor must source it from actual request/tool messages.
            trajectories.append({"task": case["task"], "public_trace": result["public_trace"],
                                 "success": result["success"], "model_calls": result["model_calls"]})
            objectives.append({"success": float(result["success"]), "negative_calls": -result["model_calls"]})
        return EvaluationBatch(outputs=outputs, scores=scores,
                               trajectories=trajectories if capture_traces else None,
                               objective_scores=objectives, num_metric_calls=len(batch))

    def make_reflective_dataset(self, candidate, eval_batch, components_to_update):
        candidate_text(candidate)
        if components_to_update != ["operating_policy"] or eval_batch.trajectories is None:
            raise ValueError("reflection requires captured operating-policy trajectories")
        return {"operating_policy": [
            {"Inputs": {"task": t["task"]}, "Generated Outputs": t["public_trace"],
             "Feedback": {"backend_success": t["success"], "model_calls": t["model_calls"],
                          "instruction": "Preserve success first; reduce unnecessary model roundtrips. Keep native API, observations, budget and finish protocol. Propose general execution guidance, not scene-specific answers."}}
            for t in eval_batch.trajectories]}
