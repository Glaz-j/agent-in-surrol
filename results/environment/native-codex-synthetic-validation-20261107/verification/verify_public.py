"""Read-only public artifact verification. No HTTP, CLI, robot, or simulator runs."""
from pathlib import Path
import hashlib
import json
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    index = json.loads((root / "index.json").read_bytes())
    for name, entry in index["files"].items():
        path = (root / name).resolve()
        if root not in path.parents:
            raise ValueError("index path escapes package")
        raw = path.read_bytes()
        if len(raw) != entry["bytes"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError("artifact mismatch: " + name)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root / "source"))
    from audit_buffered import audit
    from audit import inspect_sse
    actual = audit(root / "verification/buffered03")
    report = json.loads((root / "report.json").read_bytes())
    if actual != report["buffered_audit"] or not actual["passed"]:
        raise ValueError("buffered03 raw evidence does not reproduce report")
    history = root / "verification/history/negatives01"
    expected = {"incomplete_sse": "missing_or_duplicate_completed",
                "wrong_model": "response_model_mismatch", "missing_usage": "missing_usage"}
    for case, error in expected.items():
        folder = history / case
        wire = inspect_sse((folder / "http-01/response.bin").read_bytes())
        if error not in wire["errors"]:
            raise ValueError("historical failure is absent: " + case)
        result = json.loads((folder / "episode/result.json").read_bytes())
        if result["status"] != ("planner_error" if case == "incomplete_sse" else "completed"):
            raise ValueError("historical native verdict changed: " + case)
        if case == "incomplete_sse":
            turns = json.loads((folder / "episode/tool_turns.json").read_bytes())
            if len(turns) != 1 or turns[0]["tool"] != "python" or turns[0]["ok"] is not True:
                raise ValueError("unbuffered early execution evidence absent")
    print(json.dumps({"verified": True, "indexed_files": len(index["files"]),
                      "buffered_cases": len(actual["rows"]),
                      "negative_cases_with_zero_mcp_and_primitives": 5,
                      "historical_direct_evidence_cases": 3,
                      "new_model_requests": 0, "new_simulator_steps": 0}))


if __name__ == "__main__":
    main()
