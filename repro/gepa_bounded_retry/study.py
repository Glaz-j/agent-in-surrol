"""Keep previous spending; reject invalid proposals without robot execution.

This starts a new optimizer segment, not a checkpoint resume. All repeated
episode evaluations count against the remaining original 50/4 allocation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

from repro.online_methods.gepa_adapter import OnlinePromptAdapter, candidate_text, write_new
from repro.online_methods.study import (ROOT, GEPA, EpisodeExecutor, ReflectionModel, read, sha,
                                       digest, validate_freeze)

OLD_FREEZE = "results/online-gepa-development-v1-20261116/protocol.json"
OLD_RUN = "runs/online-gepa-development-v1-20261116"


class ConstraintAdapter(OnlinePromptAdapter):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rejections = 0

    def evaluate(self, batch, candidate, capture_traces=False):
        from gepa.core.adapter import EvaluationBatch
        for case in batch:
            if self.allowed.get(case["id"]) != case:
                raise ValueError("case outside optimization partition")
        try:
            candidate_text(candidate)
        except (ValueError, TypeError):
            self.rejections += 1
            rejection = {"constraint_valid": False, "reason": "operating_policy_schema_or_4096_character_limit",
                         "new_robot_episodes": 0, "candidate": candidate, "cases": [c["id"] for c in batch]}
            write_new(self.out / f"constraint_rejection_{self.rejections:03d}.json", rejection)
            return EvaluationBatch(outputs=[{"constraint_valid": False, "robot_evaluated": False} for _ in batch],
                                   scores=[-1.0] * len(batch),
                                   trajectories=[{"constraint_valid": False} for _ in batch] if capture_traces else None,
                                   objective_scores=[{"success": -1.0, "negative_calls": -40.0} for _ in batch],
                                   num_metric_calls=0)
        return super().evaluate(batch, candidate, capture_traces)


class ConciseReflection(ReflectionModel):
    def __call__(self, prompt):
        constraint = ("\nAdditional output-size guidance: write a concise operating policy of at most 1600 characters "
                      "inside the required proposal format. Preserve all native knowledge and behavior; do not "
                      "repeat API documentation. The unchanged hard admissibility limit is 4096 characters. "
                      "An overlong proposal will be rejected without execution; do not rely on truncation.")
        if isinstance(prompt, str):
            prompt = prompt + constraint
        else:
            prompt = [*prompt, {"role": "user", "content": constraint}]
        return super().__call__(prompt)


def prior_evidence():
    old = validate_freeze(ROOT / OLD_FREEZE)
    root = ROOT / OLD_RUN
    termination = read(root / "termination.json")
    folders = sorted((root / "evaluations").glob("eval_*"))
    if termination["status"] != "interrupted" or len(folders) != termination["evaluations"] or len(folders) != 13:
        raise ValueError("prior run identity or spending changed")
    seals = {OLD_FREEZE: sha(ROOT / OLD_FREEZE), f"{OLD_RUN}/termination.json": sha(root / "termination.json")}
    calls, tokens = 0, 0
    for folder in folders:
        result = read(folder / "result.json")
        native = read(folder / "episode/result.json")
        if result["episode_result_sha256"] != sha(folder / "episode/result.json") or native["provider_failed"] or native["infrastructure_failed"]:
            raise ValueError("prior episode missing or faulty")
        if native["candidate"] != {"operating_policy": ""} or result["accounting"] != native["accounting"]:
            raise ValueError("unexpected prior candidate/accounting")
        for relative, checksum in native["evidence_sha256"].items():
            path = (folder / "episode" / relative).resolve()
            if not path.is_relative_to((folder / "episode").resolve()) or sha(path) != checksum:
                raise ValueError("prior sealed evidence changed")
        for path in (folder / "result.json", folder / "episode/result.json", folder / "attempt.json", folder / "process.json"):
            seals[path.relative_to(ROOT).as_posix()] = sha(path)
        calls += native["accounting"]["model_calls"]
        tokens += native["accounting"]["total_tokens"]
    reflection = termination["reflection_accounting"]
    if reflection["model_calls"] != 1 or reflection["provider_failed"]:
        raise ValueError("prior reflection accounting changed")
    for record in reflection["model_records"]:
        folder = root / "reflection" / f"model_{record['attempt']:02d}"
        if sha(folder / "request.body") != record["request_sha256"] or sha(folder / "response.body") != record["response_sha256"]:
            raise ValueError("prior reflection wire evidence changed")
    return old, {"episodes": 13, "reflection_calls": 1, "episode_model_calls": calls,
                 "episode_reported_tokens": tokens, "reflection_reported_tokens": reflection["total_tokens"],
                 "receipts": seals}


def sources():
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(Path(__file__).parent.glob("*.py"))}


def freeze(out):
    old, prior = prior_evidence()
    value = {"schema": "online-gepa-bounded-continuation-v2", "parent_freeze": OLD_FREEZE,
             "parent_freeze_sha256": old["sha256"], "prior": prior, "sources": sources(),
             "remaining_episode_evaluations": 50 - prior["episodes"], "remaining_reflection_calls": 4 - prior["reflection_calls"],
             "hard_cumulative_limits": {"episodes": 50, "reflection_calls": 4},
             "optimizer_mode": "new optimizer segment from native seed policy, no reused episode scores; all repeat evaluations charged",
             "changes": ["Reflection asks for <=1600 characters; original <=4096 admissibility remains.",
                         "Invalid proposals receive constraint score -1, zero physical episodes, separate rejection receipt; never truncated or retried automatically."],
             "unchanged": ["native model and high effort", "native episode implementation", "train/optimizer-validation scenes", "valid policy objective", "official GEPA code", "held-out screen exclusion"]}
    value["sha256"] = digest(value)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    write_new(Path(out), value)
    return value


def validate(path):
    value = read(path)
    if value["sha256"] != digest({k: v for k, v in value.items() if k != "sha256"}) or value["sources"] != sources():
        raise ValueError("continuation protocol/source changed")
    old = validate_freeze(ROOT / value["parent_freeze"])
    if old["sha256"] != value["parent_freeze_sha256"]:
        raise ValueError("parent freeze changed")
    for relative, checksum in value["prior"]["receipts"].items():
        if sha(ROOT / relative) != checksum:
            raise ValueError("prior spending evidence changed")
    return value, old


def run(path, out):
    value, old = validate(path)
    sys.path.insert(0, str(GEPA / "src"))
    from gepa import optimize
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / "freeze.json", value)
    train = [c for c in old["cases"] if c["split"] == "train"]
    val = [c for c in old["cases"] if c["split"] == "optimizer_validation"]
    adapter = ConstraintAdapter(EpisodeExecutor(ROOT / OLD_FREEZE), train + val, out / "evaluations",
                                max_evaluations=value["remaining_episode_evaluations"])
    limits = dict(old["limits"], reflection_calls=value["remaining_reflection_calls"])
    reflection = ConciseReflection(out / "reflection", limits)
    started = time.monotonic()
    reserve = 2 * old["optimizer"]["reflection_minibatch_size"] + len(val)

    def stop(state):
        return (adapter.evaluations + reserve > value["remaining_episode_evaluations"] or
                reflection.transport.stopped() or (out / "STOP").exists() or
                time.monotonic() - started >= limits["study_dispatch_wall_s"])

    status = "interrupted"
    try:
        result = optimize(seed_candidate={"operating_policy": ""}, trainset=train, valset=val,
                          adapter=adapter, reflection_lm=reflection, stop_callbacks=stop,
                          run_dir=str(out / "optimizer"), display_progress_bar=False, raise_on_exception=True,
                          **dict(old["optimizer"], max_metric_calls=value["remaining_episode_evaluations"]))
        write_new(out / "optimizer-result.json", result.to_dict())
        write_new(out / "best-candidate.json", result.best_candidate)
        status = "provider_error" if reflection.transport.failed else "completed"
    finally:
        write_new(out / "termination.json", {"status": status, "new_evaluations": adapter.evaluations,
                  "cumulative_evaluations": value["prior"]["episodes"] + adapter.evaluations,
                  "reflection_accounting": reflection.transport.accounting(),
                  "cumulative_reflection_calls": value["prior"]["reflection_calls"] + reflection.transport.model_calls,
                  "constraint_rejections": adapter.rejections, "automatic_resampling": False,
                  "wall_s": time.monotonic() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["freeze", "run"])
    parser.add_argument("--out", required=True)
    parser.add_argument("--freeze")
    args = parser.parse_args()
    if args.mode == "freeze":
        print(json.dumps({"sha256": freeze(args.out)["sha256"]}))
    else:
        run(args.freeze, args.out)
