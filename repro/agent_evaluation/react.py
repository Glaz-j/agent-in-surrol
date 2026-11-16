"""ReAct's explicit think action alongside the unchanged public primitive tools.

The official ALFWorld agent recognizes a `think:` action and returns `OK.`.
Here the equivalent JSON tool has no physical side effect. It may share a
response with other tools; all model requests remain charged by the common meter.
"""
import time
from pyrualean.arms import ArmResult
from repro.paired.primitive_tools import PrimitiveToolkit


class ReActToolkit(PrimitiveToolkit):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.thoughts = []
        self._specs.append({"name": "think", "description": "Record a concise plan or update without changing the environment; returns OK.",
            "input_schema": {"type": "object", "properties": {"thought": {"type": "string", "minLength": 1}},
                             "required": ["thought"], "additionalProperties": False}})

    def execute_tool(self, name, input_dict):
        if name != "think":
            return super().execute_tool(name, input_dict)
        with self._lock:
            start = time.perf_counter()
            valid = (isinstance(input_dict, dict) and set(input_dict) == {"thought"}
                     and isinstance(input_dict["thought"], str) and bool(input_dict["thought"].strip()))
            if valid:
                self.thoughts.append(input_dict["thought"])
            self.turns.append({"index": len(self.turns), "tool": "think", "ok": valid,
                "elapsed_s": time.perf_counter() - start, "moved": False, "env_steps": 0,
                "terminated": self.robo._reported_success(), "sandbox_flags": []})
            return ArmResult({"observation": "OK."} if valid else {"error": "think requires one nonempty thought string"})
