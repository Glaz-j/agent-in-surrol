"""Recorded assistant messages, dispatched by the unchanged native planner."""
import copy
import json
from pathlib import Path
from .identity import digest


class RecordedTransport:
    """Observation-independent in-memory sequence, with no HTTP client."""
    def __init__(self, responses, *, journal: Path | None = None):
        self.responses = copy.deepcopy(responses)
        self.consumed = 0
        self.journal = journal
        if journal is not None:
            # Even an empty policy gets an explicit empty dispatch journal.
            journal.open("x", encoding="utf-8").close()

    def exhausted(self):
        return self.consumed >= len(self.responses)

    def __call__(self, url, body, timeout_s):
        del url, body, timeout_s
        if self.exhausted():
            raise RuntimeError("recorded assistant sequence exhausted")
        message = copy.deepcopy(self.responses[self.consumed])
        record = {"index": self.consumed + 1, "source_response_sha256": digest(message),
                  "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}
        if self.journal is not None:
            with self.journal.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
                handle.flush()
        self.consumed += 1
        return 200, {"model": "IN_MEMORY_RECORDED_RESPONSES", "choices": [{"message": message,
            "finish_reason": "tool_calls" if message.get("tool_calls") else "stop"}], "usage": record["usage"]}
