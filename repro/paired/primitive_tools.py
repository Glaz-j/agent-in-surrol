"""Direct-primitive interface; no upstream or adapter edits.

The interface changes, not the robot or planner. Each exposed tool calls one
documented public Robot method/property directly. Feedback and image attachment
come from the pinned upstream ArmToolkit. This is not the ``program`` arm and
not a claim to reproduce RPent's entire runtime.
"""
from __future__ import annotations

import inspect
import json
import time
import types
import typing
from pathlib import Path
from typing import Any

from pyrualean._backend import EpisodeFinished
from pyrualean.arms import ArmResult, ArmToolkit, _trim
from pyrualean.prompt import _public_members, vla_hidden


def annotation_schema(annotation: Any) -> dict[str, Any]:
    """The current SurRoL API uses these JSON-compatible argument types."""
    if annotation is Any or annotation is inspect.Signature.empty:
        return {}
    origin, args = typing.get_origin(annotation), typing.get_args(annotation)
    if origin in (typing.Union, types.UnionType):
        return {"anyOf": [annotation_schema(part) for part in args]}
    primitive = {str: "string", bool: "boolean", int: "integer", float: "number", type(None): "null"}
    if annotation in primitive:
        return {"type": primitive[annotation]}
    if origin is list:
        return {"type": "array", "items": annotation_schema(args[0]) if args else {}}
    if origin is tuple:
        if len(args) == 2 and args[1] is Ellipsis:
            return {"type": "array", "items": annotation_schema(args[0])}
        return {"type": "array", "prefixItems": [annotation_schema(part) for part in args],
                "minItems": len(args), "maxItems": len(args)}
    if origin is typing.Literal:
        return {"enum": list(args)}
    raise TypeError(f"unreviewed tool argument type: {annotation!r}")


def method_schema(method) -> dict[str, Any]:
    signature = inspect.signature(method)
    annotations = typing.get_type_hints(method)
    properties, required = {}, []
    for name, parameter in signature.parameters.items():
        if name == "self":
            continue
        if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD, parameter.POSITIONAL_ONLY):
            raise TypeError(f"cannot expose non-keyword API parameter: {name}")
        schema = annotation_schema(annotations.get(name, parameter.annotation))
        if parameter.default is inspect.Parameter.empty:
            required.append(name)
        else:
            json.dumps(parameter.default)  # Fail closed instead of stringifying unknown defaults.
            schema["default"] = parameter.default
        properties[name] = schema
    return {"type": "object", "properties": properties, "required": required,
            "additionalProperties": False}


class PrimitiveToolkit(ArmToolkit):
    """Duck-compatible with run_openai_agent, without a Python execution tool.

    Decision cap = number of recognized non-finish tool invocations, including
    invalid Python-signature arguments. It is NOT an LLM-reply budget. The paired
    experiment may leave it unset and cap successful model replies separately.
    """
    interface = "primitive_tools"

    def __init__(self, robo, *, workspace: Path, images="on-motion", feedback="rich", max_turns=None):
        super().__init__(robo, arm="cells", workspace=workspace, images=images,
                         feedback=feedback, max_turns=max_turns)
        self._decision_index = 0
        hidden, _ = vla_hidden(type(robo), getattr(robo, "_primitives", "full"))
        self._members = {name: member for name, member in _public_members(type(robo)).items()
                         if name not in hidden}
        self._bindings = {}
        self._specs = []
        for name, member in self._members.items():
            property_member = isinstance(member, property)
            tool_name = f"get_{name}" if property_member else name
            self._bindings[tool_name] = (name, property_member)
            if property_member:
                schema = {"type": "object", "properties": {}, "additionalProperties": False}
                description = f"Read the documented robo.{name} property."
            else:
                schema = method_schema(member)
                description = f"Call the documented robo.{name} method."
            if name in ("image", "artifact"):
                description += (" The image bytes/array returned by this primitive are displayed in the tool reply; "
                                "this is equivalent to displaying that return value in a code cell.")
            self._specs.append({"name": tool_name, "description": description, "input_schema": schema})
        self._specs.extend(spec for spec in super().get_tools_spec() if spec["name"] == "finish")

    @property
    def decision_calls(self) -> int:
        return self._decision_index

    def get_tools_spec(self) -> list[dict[str, Any]]:
        return self._specs

    def execute_tool(self, name: str, input_dict: dict[str, Any]) -> ArmResult:
        # The lock, per-turn ledger interval, finish record, budget guard,
        # feedback, image policy and error transport mirror the native toolkit.
        with self._lock:
            started = time.perf_counter()
            before = self._snapshot()
            if name == "finish":
                result = self._finish(input_dict)
            elif name not in self._bindings:
                result = ArmResult({"error": f"unknown tool: {name}"})
            elif not self._budget_left(self._decision_index):
                result = ArmResult({"error": "call budget exhausted: the episode is over, call finish"})
            else:
                self._decision_index += 1
                extra = {"primitive_decision": self._decision_index}
                method_name, is_property = self._bindings[name]
                try:
                    if is_property:
                        if input_dict:
                            raise TypeError("a read-only property takes no arguments")
                        value = getattr(self.robo, method_name)
                    else:
                        method = getattr(self.robo, method_name)
                        # Reject extra/missing fields before touching the robot.
                        inspect.signature(method).bind(**input_dict)
                        value = method(**input_dict)
                    if method_name in ("image", "artifact"):
                        self._displayed.append(value)
                        extra["value"] = "image return value displayed below"
                    elif value is not None:
                        extra["value"] = _trim(repr(value), 4000)
                except EpisodeFinished as exc:
                    extra["episode_finished"] = exc.reason
                except Exception as exc:
                    extra["exception"] = _trim(f"{type(exc).__name__}: {exc}", 4000)
                extra["elapsed_s"] = round(time.perf_counter() - started, 2)
                result = self._feedback(before, extra)
            calls_before, steps_before = before
            records = self.robo._ledger.records[calls_before:]
            steps_after = self.robo._backend.env_steps()
            self.turns.append({
                "index": len(self.turns), "tool": name,
                "elapsed_s": round(time.perf_counter() - started, 3),
                "ok": "error" not in result.result,
                "moved": bool(result.result.get("moved", any(r.stateful for r in records))),
                "env_steps": result.result.get("env_steps", steps_after - steps_before
                                               if steps_before is not None and steps_after is not None else None),
                "terminated": self.robo._reported_success(), "sandbox_flags": [],
            })
            return result
