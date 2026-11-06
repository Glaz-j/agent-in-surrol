"""Paired cells/direct-tools protocol using the unchanged upstream planner.

The historical 100-episode baseline used 40 interface calls, whereas this
condition limits valid model replies. They are different experiment protocols.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from pyrualean.arms import IMAGE_NOTES, arm_contract, robot_words
from pyrualean.openai_runtime import run_openai_agent
from pyrualean.prompt import api_reference, knowledge_text
from . import CORRECTION_VERSION, INFORMATION_CONDITION
from .corrections import correct_api_reference, correct_prompt_sources


@dataclass
class ModelReplyBudget:
    """Counts HTTP attempts separately from valid model replies.

    The native runtime checks should_stop before the next request, NOT midway
    through a returned tool-call batch. Thus reply K may execute all its calls,
    while request K+1 is not sent. A malformed JSON tool argument still consumed
    the reply; provider failures/429 retries count as HTTP attempts, not replies.
    """
    transport: Callable
    max_replies: int
    http_attempts: int = 0
    successful_replies: int = 0
    response_models: list[dict] = field(default_factory=list)
    journal: Path | None = None

    def __post_init__(self):
        if self.max_replies < 1:
            raise ValueError("max_replies must be positive")

    def __call__(self, url: str, body: dict, timeout_s: float):
        if self.exhausted():
            raise RuntimeError("model reply budget already exhausted")
        self.http_attempts += 1
        record = {"attempt": self.http_attempts, "status_code": None,
                  "response_model": None, "valid_reply": False, "usage": None}
        try:
            status, payload = self.transport(url, body, timeout_s)
        except Exception as exc:
            record["transport_error_type"] = type(exc).__name__
            self._record(record)
            raise
        record.update(status_code=status,
                      response_model=payload.get("model") if isinstance(payload, dict) else None,
                      usage=payload.get("usage") if isinstance(payload, dict) else None,
                      valid_reply=bool(status == 200 and isinstance(payload, dict) and payload.get("choices")))
        if record["valid_reply"]:
            self.successful_replies += 1
        self._record(record)
        return status, payload

    def _record(self, record):
        self.response_models.append(record)
        if self.journal is not None:
            with self.journal.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()

    def exhausted(self) -> bool:
        return self.successful_replies >= self.max_replies


def paired_prompts(card, adapter, *, budget_s: float, model_reply_budget: int,
                   max_decisions: int | None, feedback: str, images: str,
                   primitives: str = "full", correction_version: str = CORRECTION_VERSION,
                   metadata: dict | None = None) -> tuple[dict[str, str], str]:
    """Identical API, knowledge and initial card bytes; only interface contracts differ."""
    original_api = api_reference(adapter.robot_cls, primitives=primitives)
    api, api_corrections = correct_api_reference(card.robot, original_api, version=correction_version)
    original_knowledge = knowledge_text(adapter.knowledge, primitives=primitives).strip()
    original_card = card.render()
    card, knowledge, correction = correct_prompt_sources(card, original_knowledge, version=correction_version)
    correction["applied"].extend(api_corrections)
    context = "\n\n".join(["# API reference (the `robo` object)\n\n" + api, knowledge, card.render()])
    if metadata is not None:
        metadata.update(correction=correction, information_condition=INFORMATION_CONDITION)
        for name, source in (("original_api_reference", original_api), ("api_reference", api), ("original_knowledge", original_knowledge),
                             ("corrected_knowledge", knowledge), ("original_card", original_card),
                             ("corrected_card", card.render())):
            metadata[name + "_sha256"] = hashlib.sha256(source.encode()).hexdigest()
    budget = (
        f"# Shared experiment budget\nAt most {model_reply_budget} model replies, "
        f"{budget_s:g} seconds and {card.max_env_steps} simulator steps. "
        "All calls in the final allowed model reply execute in sequence; subsequent replies are refused. "
        "A reply may contain multiple tools. `finish` and replies without tool calls consume a model reply. "
        "Provider retries are recorded separately. "
        + (f"Additionally at most {max_decisions} non-finish interface calls."
           if max_decisions is not None else "There is no separate interface-call ceiling.")
        + "\nEvery model request uses tool_choice=required; no continuation nudges are injected."
    )
    cell_contract = arm_contract(
        "cells", budget_s=int(budget_s), max_env_steps=card.max_env_steps,
        max_programs=None, images=images, feedback=feedback, guides=False,
        budget_mode="calls" if max_decisions is not None else "wall",
        robot=robot_words(adapter, primitives),
    )
    # Keep the native description of code execution and its sandbox, but not
    # its generic live-task scoring (wrong for ActiveTrack) or generic camera
    # note (images=none still permits explicit display in the implementation).
    cell_contract = cell_contract.split("# How the episode is scored", 1)[0].rstrip()
    old_image_note = IMAGE_NOTES[images].format(show_examples=adapter.show_examples)
    if cell_contract.count(old_image_note) != 1:
        raise ValueError("native camera contract drifted; review before running the paired condition")
    cell_contract = cell_contract.replace(old_image_note, "")
    tool_contract = (
        "# How you control the robot\nCall the provided function tools directly. "
        "Each method tool invokes exactly one documented robo method with the supplied JSON arguments; "
        "get_NAME reads the documented robo.NAME property. There is no Python execution tool. "
        "You may issue multiple independent tools in one model reply; they execute in order. "
        "Call finish(status, summary) when done.\n"
        f"Feedback mode is {feedback}. "
        "Primitive return values use the same trailing-expression representation as cells. "
        "image/artifact return values are displayed as pixels (equivalent to display(robo.image(...))); "
        "show uses the common image policy.\n"
    )
    if card.task == "ActiveTrack":
        if card.max_env_steps != 500:
            raise ValueError("the paired ActiveTrack condition requires its native 500-step horizon")
        scoring = (
            "# Shared task scoring and termination\nActiveTrack has no instantaneous success event. "
            "Success means completing all 500 simulator steps without losing the target. "
            "Reaching the 500-step horizon while the target remains in view is a pass. "
            "Stopping earlier, including an early finish, does not satisfy this survival criterion. "
            "The existing backend's survival verdict is authoritative; your finish summary cannot change it. "
            "For this paired condition the host fixes the trajectory seed during boot and verifies the complete "
            "trajectory and initial scene across interfaces. This supersedes legacy unpinned entropy descriptions. "
            "The trajectory diagnostics are not additional policy observations."
        )
    else:
        scoring = (
            "# Shared task scoring and termination\nSuccess is the existing SurRoL task predicate, "
            "latched when the simulator reports it. The backend verdict is authoritative; "
            "your finish summary cannot change it. A model-reply, wall-clock or simulator-step limit "
            "ends further work; if the native success predicate has not fired, the episode is unsuccessful."
        )
    scoring += ("\nCall finish with your status and summary when done. After an episode stop, "
                "further motion is refused. No reset or new episode is allowed.")
    image_policy = {
        "none": "No automatic camera images or show-request images are attached. Explicit display remains enabled.",
        "on-demand": "There are no automatic camera images. show requests attach the selected camera; explicit display remains enabled.",
        "on-motion": "After a motion call, the robot's configured ON_MOTION_IMAGES are attached. Explicit display remains enabled.",
    }[images]
    camera = ("# Shared image transport\n" + image_policy +
              " In cells, display(image) displays a returned image; direct image/artifact tools display that same "
              "return value. Thus images=none is not a strict no-image ablation. Available cameras: " +
              (", ".join(adapter.cameras) or "none") + ". "
              "This image contract governs the public image/show methods if legacy prose conflicts.")
    shared = "\n\n".join((scoring, camera, budget, context))
    return {"cells": cell_contract + "\n\n" + shared,
            "primitive_tools": tool_contract + "\n\n" + shared}, \
           hashlib.sha256(shared.encode()).hexdigest()


def run_paired_runtime(toolkit, prompt: str, images: list[str | Path], *, interface: str,
                       transport: Callable, out_dir: Path, model: str = "gpt-6-astra",
                       model_reply_budget: int = 40, budget_s: float = 600,
                       max_tokens: int = 8192, reasoning_effort: str = "high",
                       max_decisions: int | None = None, retries: int = 2,
                       sleep: Callable | None = None, request_timeout_s: float = 900,
                       base_url: str = "http://transport-injected.invalid/v1",
                       common_context_sha256: str | None = None,
                       prompt_metadata: dict | None = None) -> dict[str, Any]:
    """One fresh episode; no reset/retry, no mutation of run_openai_agent."""
    if interface not in ("cells", "primitive_tools"):
        raise ValueError("the paired experiment compares cells and primitive_tools")
    if toolkit.max_turns != max_decisions:
        raise ValueError("toolkit decision ceiling differs from the declared protocol")
    if interface == "cells" and getattr(toolkit, "interface", None) == "primitive_tools":
        raise ValueError("toolkit and declared interface differ")
    if interface == "primitive_tools" and getattr(toolkit, "interface", None) != "primitive_tools":
        raise ValueError("toolkit and declared interface differ")
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise ValueError("refusing to overwrite an earlier attempt")
    out_dir.mkdir(parents=True, exist_ok=True)
    protocol = {
        "schema": "pyrua-surrol-paired-protocol-v1", "interface": interface, "model": model,
        "information_condition": INFORMATION_CONDITION, "prompt_metadata": prompt_metadata or {},
        "model_reply_budget": model_reply_budget, "interface_call_ceiling": max_decisions,
        "budget_s": budget_s, "feedback": toolkit.feedback, "images": toolkit.images,
        "tool_choice": "required", "nudges": 0, "max_tokens": max_tokens,
        "reasoning_effort": reasoning_effort, "common_context_sha256": common_context_sha256,
        "finish_counts_as_model_reply": True, "batch_semantics": "execute_final_reply_entirely",
        "provider_retry_count": retries,
        "initial_images": [{"name": Path(path).name,
                            "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()} for path in images],
        "tool_schema_sha256": hashlib.sha256(json.dumps(toolkit.get_tools_spec(), sort_keys=True).encode()).hexdigest(),
        "outer_process_watchdog_required": True,
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
    }
    (out_dir / "protocol.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    (out_dir / "prompt.txt").write_text(prompt, encoding="utf-8")
    (out_dir / "tool_schema.json").write_text(json.dumps(toolkit.get_tools_spec(), indent=2), encoding="utf-8")
    budget = ModelReplyBudget(transport, model_reply_budget, journal=out_dir / "responses.jsonl")
    extra = {"sleep": sleep} if sleep is not None else {}
    generation = run_openai_agent(
        prompt, images, toolkit, model=model, base_url=base_url, api_key=None,
        max_turns=max_decisions, budget_s=budget_s, out_dir=out_dir, arm="cells",
        max_tokens=max_tokens, extra_body={"reasoning_effort": reasoning_effort},
        tool_choice="required", nudges=0, retries=retries, request_timeout_s=request_timeout_s,
        transport=budget, should_stop=budget.exhausted,
        on_timeout=lambda: toolkit.robo._stop_episode("timeout"), **extra,
    )
    generation["response_models"] = budget.response_models
    generation["actual_models"] = sorted({r["response_model"] for r in budget.response_models
                                           if isinstance(r["response_model"], str)})
    generation["missing_response_model_count"] = sum(r["valid_reply"] and r["response_model"] is None
                                                    for r in budget.response_models)
    generation["model_identity_note"] = "model is the requested routing name; response_models are returned provider fields"
    generation["successful_model_replies"] = budget.successful_replies
    generation["http_attempts"] = budget.http_attempts
    accounting = {
        "successful_model_replies": budget.successful_replies, "http_attempts": budget.http_attempts,
        "reply_budget_exhausted": budget.exhausted(),
        "tool_calls_requested": sum(generation["tool_calls"].values()),
        "interface_calls_executed": sum(turn["tool"] != "finish" for turn in toolkit.turns),
        "decision_calls_consumed": getattr(toolkit, "decision_calls", getattr(toolkit, "_cell_index", None)),
        "finish_calls_executed": sum(turn["tool"] == "finish" for turn in toolkit.turns),
        "primitive_calls": len(toolkit.robo._ledger),
        "stateful_primitive_calls": toolkit.robo._ledger.stateful_calls(),
        "env_steps": toolkit.robo._backend.env_steps(),
        "environment_success": bool(toolkit.robo._backend.solved()),
        "input_tokens": generation["input_tokens"], "output_tokens": generation["output_tokens"],
        "cached_input_tokens": generation["cached_input_tokens"],
        "reasoning_output_tokens": generation["reasoning_output_tokens"],
        "total_tokens": generation["total_tokens"],
        "provider_usage_reports": sum(isinstance(r.get("usage"), dict) for r in budget.response_models),
        "cost_usd": None,
        "generation_status": generation["status"], "finish": toolkit.finish,
        "termination_reason": ("finish" if toolkit.finish is not None else
                               generation["status"] if generation["status"] != "completed" else
                               "model_reply_budget" if budget.exhausted() else "model_stopped_calling_tools"),
    }
    (out_dir / "accounting.json").write_text(json.dumps(accounting, indent=2), encoding="utf-8")
    (out_dir / "generation.json").write_text(json.dumps(generation, indent=2), encoding="utf-8")
    (out_dir / "tool_turns.json").write_text(json.dumps(toolkit.turns, indent=2), encoding="utf-8")
    toolkit.robo._ledger.write_jsonl(out_dir / "calls.jsonl")
    return accounting
