"""Public-only repair feedback; parsing never executes policy text or a robot.

Only already displayed native tool output and allowlisted ledger fields enter
the extractor. Caller supplies an independently audited verdict and identity.
Printed text is evidence of what the policy saw, not a trusted physics oracle.
Ambiguous bindings stay unknown. No host diagnostics or simulator state is read.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import math
from pathlib import Path
import re

from .candidate import PUBLIC_DATA_FIELDS
from .identity import digest

VERSION = "repair-public-feedback-v2"
SIGNATURE_KINDS = (
    "post_lift_not_holding", "move_unreached_then_release", "move_unreached", "policy_exception",
    "horizon_failure", "wall_timeout_failure", "policy_exception_unlocated",
    "false_success_finish", "other_failure",
)
PSM_TASKS = ("BiPegTransfer", "NeedleRegrasp", "PegTransfer")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_REPR_FIELDS = dict(PUBLIC_DATA_FIELDS)
_REPR_FIELDS["State"] -= {"tip_to_goal", "tip_to_achieved"}
_REPR_FIELDS["Move"] -= {"final_yaw", "yaw_error", "yaw_reached"}
_REPR_START = re.compile(r"\b(" + "|".join(sorted(_REPR_FIELDS, key=len, reverse=True)) + r")\s*\(")
_BOOLS = frozenset("holding success terminated truncated reached angle_reached jaws_blocked "
                  "grasp_constraint close in_view lost ok".split())
_INTS = frozenset("step steps_left arm n_arms steps_used max_steps".split())
_VECTORS = frozenset("tip_pos tip_euler object_pos grasp_point place_point achieved_goal desired_goal "
    "target_xyz start_xyz final_xyz eef_pos target_ndc target_px action start_ndc final_ndc".split())
_OPTIONAL = frozenset("object_pos object_yaw grasp_point place_point misorientation in_view target_ndc "
                      "image_err_px wz misorientation_before misorientation_after".split())
_STRINGS = frozenset({"rot_kind", "mode", "artifact_name"})
_ARGS = {
    "view_env_state": {"step", "arm"},
    "move_to": {"arm", "xyz", "gripper", "target_angle", "tol", "step_clip", "max_steps"},
    "move_to_both": {"xyz0", "xyz1", "gripper0", "gripper1", "target_angle0", "target_angle1",
                     "tol", "step_clip", "max_steps"},
    "set_gripper": {"close", "arm", "steps"}, "home": {"arm", "max_steps"},
    "roll_to": {"target_deg", "tol_deg", "step_deg", "max_steps"},
    "roll_by": {"delta_deg", "tol_deg", "step_deg", "max_steps"},
    "look": set(), "cvc": {"pan", "tilt", "dolly", "steps"},
    "track": {"steps", "target_px", "tol_px", "gain", "max_action", "dolly"},
}
_SUMMARIES = frozenset().union(*_REPR_FIELDS.values())
_RETURN_TOOLS = {"State": {"view_env_state"}, "EcmState": {"view_env_state"},
    "Move": {"move_to", "home"}, "EcmMove": {"move_to", "home"},
    "MovePair": {"move_to_both"}, "Gripper": {"set_gripper"}, "Roll": {"roll_to", "roll_by"},
    "View": {"look"}, "Cvc": {"cvc"}, "Track": {"track"}}


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _finite(value):
    if value is None or type(value) in (str, bool, int):
        return True
    if type(value) is float:
        return math.isfinite(value)
    if type(value) in (list, tuple):
        return all(_finite(item) for item in value)
    if type(value) is dict:
        return all(type(key) is str and _finite(item) for key, item in value.items())
    return False


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _public_value(value):
    return (_finite(value) and not isinstance(value, dict)
            and (not isinstance(value, (list, tuple)) or all(_public_value(item) for item in value)))


def validate_identity(identity):
    fields = {"task", "policy_sha256", "case_id", "environment_identity", "initial_identity"}
    _need(type(identity) is dict and set(identity) == fields, "invalid feedback identity fields")
    _need(type(identity["task"]) is str and identity["task"], "missing task")
    _need(type(identity["case_id"]) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,127}", identity["case_id"]),
          "case_id must be an opaque textual identifier")
    for key in fields - {"task", "case_id"}:
        _need(type(identity[key]) is str and _SHA.fullmatch(identity[key]), "invalid " + key)
    return copy.deepcopy(identity)


def _literal(node):
    if isinstance(node, ast.Constant) and type(node.value) in (str, bool, int, float, type(None)):
        _need(_finite(node.value), "non-finite literal")
        return node.value
    if isinstance(node, (ast.Tuple, ast.List)):
        return [_literal(item) for item in node.elts]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _literal(node.operand)
        _need(type(value) in (int, float), "unary operation on non-number")
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.Call):
        return _data_call(node)
    raise ValueError("not a public data literal")


def _data_call(node):
    _need(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
          and node.func.id in _REPR_FIELDS and not node.args, "not a public dataclass repr")
    kind, values = node.func.id, {}
    for keyword in node.keywords:
        key = keyword.arg
        _need(key in _REPR_FIELDS[kind] and key not in values, "unknown/duplicate repr field")
        value = _literal(keyword.value)
        if kind == "MovePair":
            _need(type(value) is dict and value.get("kind") == "Move", "invalid nested MovePair")
        else:
            _need(not isinstance(value, dict), "nested constructors outside MovePair")
            if value is None:
                _need(key in _OPTIONAL, "unexpected null field")
            elif key in _BOOLS:
                _need(type(value) is bool, "invalid boolean field")
            elif key in _INTS:
                _need(type(value) is int, "invalid integer field")
            elif key in _STRINGS:
                _need(type(value) is str, "invalid string field")
            elif key == "objects":
                _need(type(value) is list and all(type(item) is list and len(item) == 3
                      and type(item[0]) is int and all(_number(v) for v in item[1:]) for item in value), "invalid public objects tuple")
            elif key in _VECTORS:
                lengths = (1, 3) if key in {"achieved_goal", "desired_goal"} else (2,) if key in {
                    "target_ndc", "target_px", "start_ndc", "final_ndc"} else (3,)
                _need(type(value) is list and len(value) in lengths and all(_number(v) for v in value), "invalid vector field")
            else:
                _need(_number(value), "invalid numeric field")
        values[key] = value
    return {"kind": kind, "fields": values, "complete": set(values) == _REPR_FIELDS[kind]}


def _closing(text, start):
    depth, quote, escaped = 0, None, False
    for index in range(start, min(len(text), start + 100000)):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index + 1
    return None


def parse_public_reprs(text, source):
    """Return parsed whitelist records and diagnostics, with character spans.

    ast.parse only builds syntax. Every value is decoded by the restricted
    literal walker above; no eval, exec, import, constructor or callback runs.
    """
    _need(type(text) is str, "public output must be text")
    records, diagnostics, cursor = [], [], 0
    while match := _REPR_START.search(text, cursor):
        end = _closing(text, text.index("(", match.start()))
        ref = {**source, "span": [match.start(), end if end is not None else len(text)]}
        if end is None:
            diagnostics.append({"reason": "truncated_repr", "kind": match.group(1), "source": ref})
            break
        raw = text[match.start():end]
        cursor = end
        try:
            tree = ast.parse(raw, mode="eval")
            _need(sum(1 for _ in ast.walk(tree)) <= 3000, "repr too complex")
            data = _data_call(tree.body)
        except (ValueError, SyntaxError, TypeError, RecursionError) as exc:
            diagnostics.append({"reason": "invalid_repr", "kind": match.group(1), "error_type": type(exc).__name__, "source": ref})
            continue
        lines = raw.splitlines(keepends=True)
        def offset(line, column):
            return sum(len(part) for part in lines[:line - 1]) + len(lines[line - 1].encode("utf-8")[:column].decode("utf-8"))
        field_sources = {keyword.arg: {**ref, "field": keyword.arg, "span": [
            match.start() + offset(keyword.value.lineno, keyword.value.col_offset),
            match.start() + offset(keyword.value.end_lineno, keyword.value.end_col_offset)]}
            for keyword in tree.body.keywords}
        records.append({**data, "source": ref, "field_sources": field_sources})
        if not data["complete"]:
            diagnostics.append({"reason": "incomplete_repr", "kind": data["kind"], "source": ref})
    return records, diagnostics


def _safe_object(value, keys, diagnostics, location):
    if type(value) is not dict:
        diagnostics.append({"reason": "missing_public_object", "location": location})
        return {}
    result = {}
    for key, item in value.items():
        if key in keys and _public_value(item):
            result[key] = copy.deepcopy(item)
        else:
            diagnostics.append({"reason": "field_not_usable", "location": location, "field": str(key)})
    return result


def _exception_class(value):
    if type(value) is not str:
        return None
    match = re.match(r"^([A-Za-z_]\w*(?:Error|Exception))(?::|\b)", value.strip())
    return match.group(1) if match else None


def _ledger_events(calls, source_hash, diagnostics):
    _need(type(calls) is list, "calls must be a list")
    events = []
    for position, row in enumerate(calls):
        _need(type(row) is dict and type(row.get("index")) is int and row["index"] == position,
              "ledger indices must be contiguous and ordered")
        tool = row.get("tool")
        _need(type(tool) is str, "ledger tool must be text")
        arguments = _safe_object(row.get("kwargs"), _ARGS.get(tool, set()), diagnostics, f"call:{position}:arguments")
        summary = _safe_object(row.get("summary"), _SUMMARIES, diagnostics, f"call:{position}:summary")
        after = summary.get("step")
        after = after if type(after) is int and after >= 0 else None
        consumed = row.get("env_steps")
        consumed = consumed if type(consumed) is int and consumed >= 0 else None
        stateful = row.get("stateful") if type(row.get("stateful")) is bool else None
        before = after - consumed if after is not None and consumed is not None and consumed <= after else None
        if stateful is False:
            before = after
        events.append({"index": position, "primitive": tool if tool in _ARGS else "unknown",
            "arguments": arguments, "summary": summary, "stateful": stateful,
            "step_before": before, "step_after": after, "env_steps": consumed,
            "cell_id": None, "returns": [], "exception_class": _exception_class(row.get("error")),
            "source": {"file": "calls.jsonl", "sha256": source_hash, "line": position + 1}})
    return events


def _public_outputs(messages, source_hash, diagnostics):
    _need(type(messages) is list, "messages must be a list")
    records, exceptions, cell_ids = [], [], []
    for index, message in enumerate(messages):
        if type(message) is not dict or message.get("role") != "tool":
            continue
        content = message.get("content")
        try:
            payload = json.loads(content) if type(content) is str else content
        except (ValueError, TypeError):
            diagnostics.append({"reason": "tool_content_not_json", "message_index": index})
            continue
        if type(payload) is not dict:
            diagnostics.append({"reason": "unsupported_tool_content", "message_index": index})
            continue
        cell = payload.get("cell")
        cell = cell if type(cell) is int and cell > 0 else None
        if cell is not None:
            cell_ids.append(cell)
        for field in ("stdout", "value"):
            text = payload.get(field)
            if type(text) is str:
                parsed, issues = parse_public_reprs(text, {"file": "messages.json", "sha256": source_hash,
                    "message_index": index, "content_field": field, "cell_id": cell})
                records.extend(parsed)
                diagnostics.extend(issues)
        exception = _exception_class(payload.get("exception"))
        if exception:
            exceptions.append({"cell_id": cell, "exception_class": exception,
                "source": {"file": "messages.json", "sha256": source_hash, "message_index": index,
                           "content_field": "exception"}})
    return records, exceptions, cell_ids


def _matches(record, event):
    kind, fields = record["kind"], record["fields"]
    if event["primitive"] not in _RETURN_TOOLS[kind]:
        return False
    args, summary = event["arguments"], event["summary"]
    if kind in ("State", "EcmState", "View"):
        if "step" not in fields or event["step_after"] != fields["step"]:
            return False
        if kind == "State" and ("arm" not in fields or fields["arm"] != args.get("arm")):
            return False
    elif kind in ("Move", "EcmMove"):
        if "target_xyz" not in fields or fields["target_xyz"] != args.get("xyz"):
            return False
        if "steps_used" not in fields or fields["steps_used"] != event["env_steps"]:
            return False
    elif kind == "MovePair":
        for arm, name in enumerate(("first", "second")):
            child = fields.get(name, {}).get("fields", {})
            if "target_xyz" not in child or "steps_used" not in child or "xyz" + str(arm) not in args \
                    or child["target_xyz"] != args["xyz" + str(arm)] or child["steps_used"] != event["env_steps"]:
                return False
    elif kind == "Gripper":
        if "close" not in fields or "steps_used" not in fields or "close" not in args \
                or fields["close"] is not args["close"] or fields["steps_used"] != event["env_steps"]:
            return False
    else:
        if "steps_used" in fields and fields["steps_used"] != event["env_steps"]:
            return False
        # No guess from type alone when no distinguishing public key exists.
        if not set(fields).intersection(summary):
            return False
    return all(fields[key] == value for key, value in summary.items() if key in fields)


def _bind(records, events, diagnostics):
    for record in records:
        matches = [event for event in events if _matches(record, event)]
        record["event_index"] = matches[0]["index"] if len(matches) == 1 else None
        record["candidate_event_indices"] = [event["index"] for event in matches]
        if len(matches) != 1:
            diagnostics.append({"reason": "ambiguous_binding" if matches else "unmatched_repr",
                                "source": record["source"], "candidate_event_indices": record["candidate_event_indices"]})
        else:
            matches[0]["returns"].append(record)
    for event in events:
        cells = {record["source"]["cell_id"] for record in event["returns"]
                 if record["source"]["cell_id"] is not None}
        event["cell_id"] = next(iter(cells)) if len(cells) == 1 else None
        if len(cells) > 1:
            diagnostics.append({"reason": "conflicting_cell_binding", "event_index": event["index"]})


def _one_return(event, kind):
    found = [row for row in event["returns"] if row["kind"] == kind]
    if not found or len({digest(row["fields"]) for row in found}) != 1:
        return None
    return found[0]


def _arm(event):
    value = event["arguments"].get("arm")
    return value if type(value) is int and value in (0, 1) else "unknown"


def _arm_events(events, arm):
    return [event for event in events if event["stateful"] is True
            and (_arm(event) == arm or event["primitive"] == "move_to_both")]


def _states(events, arm):
    return [(event, row) for event in events if (row := _one_return(event, "State")) is not None
            and row["fields"].get("arm") == arm]


def _motion_views(event):
    if event["primitive"] in {"move_to", "home"}:
        returned = _one_return(event, "Move") or _one_return(event, "EcmMove")
        return [(_arm(event), {**event["summary"], **(returned["fields"] if returned else {})}, returned)]
    if event["primitive"] == "move_to_both":
        pair = _one_return(event, "MovePair")
        if pair:
            return [(arm, pair["fields"][name]["fields"], pair["fields"][name])
                    for arm, name in enumerate(("first", "second")) if name in pair["fields"]]
    return []


def failure_signatures(events, outcome, exceptions):
    if not outcome["audited"] or outcome["environment_success"] is not False:
        return []
    signatures = []
    for event in events:
        arm, index = _arm(event), event["index"]
        for arm, summary, move in _motion_views(event):
            same_arm = _arm_events(events, arm) if arm != "unknown" else []
            previous = next((item for item in reversed(same_arm) if item["index"] < index), None)
            following = next((item for item in same_arm if item["index"] > index), None)
            states = _states(events, arm)
            post = [(e, s) for e, s in states if e["index"] > index and s["fields"].get("step") == event["step_after"]]
            pre = [(e, s) for e, s in states if previous and e["index"] < previous["index"]]
            if move and move["complete"] and previous and previous["primitive"] == "set_gripper" \
                    and previous["arguments"].get("close") is True and len(post) == 1 and pre:
                mv, after, before = move["fields"], post[0][1]["fields"], pre[-1][1]["fields"]
                scale = after.get("world_scale")
                positions = [mv.get("start_xyz"), mv.get("final_xyz"), before.get("object_pos"), after.get("object_pos")]
                if _number(scale) and scale > 0 and all(type(p) is list and len(p) == 3 and all(_number(v) for v in p) for p in positions):
                    if mv.get("reached") is True and after.get("holding") is False \
                            and positions[1][2] - positions[0][2] >= 0.01 * scale \
                            and positions[3][2] - positions[2][2] <= 0.002 * scale:
                        signatures.append({"kind": "post_lift_not_holding", "arm": arm, "event_index": index})
            if all(summary.get(key) is False for key in ("reached", "terminated", "truncated")):
                release = following and following["primitive"] == "set_gripper" and following["arguments"].get("close") is False
                signatures.append({"kind": "move_unreached_then_release" if release else "move_unreached",
                    "arm": arm, "event_index": index, **({"release_index": following["index"]} if release else {})})
        if event["exception_class"]:
            signatures.append({"kind": "policy_exception", "arm": _arm(event), "event_index": index,
                               "exception_class": event["exception_class"]})
    # A printed return can bind a cell to some calls, not establish its entire
    # call interval. Unprinted later calls may precede the exception. Only a
    # ledger exception above has a known primitive position; never interpolate.
    unlocated = bool(exceptions)
    if not signatures:
        kind = ("horizon_failure" if outcome["env_steps"] == outcome["max_episode_steps"]
                else "wall_timeout_failure" if outcome["status"] == "timeout"
                else "policy_exception_unlocated" if unlocated
                else "false_success_finish" if outcome["finish_status"] == "success" else "other_failure")
        signatures = [{"kind": kind, "arm": "unknown", "event_index": None}]
    return sorted(signatures, key=lambda s: (s["event_index"] if s["event_index"] is not None else math.inf,
                                           SIGNATURE_KINDS.index(s["kind"]), str(s["arm"])))


def _validate_outcome(outcome):
    keys = {"audited", "environment_success", "status", "env_steps", "max_episode_steps", "finish_status"}
    _need(type(outcome) is dict and set(outcome) == keys, "invalid outcome fields")
    _need(type(outcome["audited"]) is bool, "audited must be boolean")
    _need(type(outcome["max_episode_steps"]) is int and outcome["max_episode_steps"] > 0, "invalid horizon")
    _need(type(outcome["status"]) is str, "invalid outcome status")
    _need(outcome["finish_status"] in (None, "success", "failure", "stuck"), "invalid finish status")
    if outcome["audited"]:
        _need(type(outcome["environment_success"]) is bool and outcome["status"] in {"completed", "timeout", "malformed"},
              "only audited native policy terminals can label a failure")
        _need(type(outcome["env_steps"]) is int and 0 <= outcome["env_steps"] <= outcome["max_episode_steps"], "invalid env_steps")
    else:
        _need(outcome["environment_success"] is None, "unaudited verdict must be unknown")
        _need(outcome["env_steps"] is None or type(outcome["env_steps"]) is int
              and 0 <= outcome["env_steps"] <= outcome["max_episode_steps"], "invalid unknown env_steps")
    return copy.deepcopy(outcome)


def extract_feedback(identity, outcome, messages, calls, *, source_hashes, tool_turns=None):
    """Pure extraction. No filesystem, network, simulator or candidate execution."""
    identity, outcome = validate_identity(identity), _validate_outcome(outcome)
    _need(type(source_hashes) is dict and {"messages", "calls"} <= set(source_hashes)
          and all(type(v) is str and _SHA.fullmatch(v) for v in source_hashes.values()), "missing public source hashes")
    diagnostics = []
    events = _ledger_events(calls, source_hashes["calls"], diagnostics)
    records, exceptions, cells = _public_outputs(messages, source_hashes["messages"], diagnostics)
    _bind(records, events, diagnostics)
    if tool_turns is not None:
        # Tool-turn counters alone are not a full State or a unique call range.
        _need(type(tool_turns) is list, "tool_turns must be a list")
    signatures = failure_signatures(events, outcome, exceptions)
    printed_goals = [record for record in records if record["kind"] in ("State", "EcmState")
                     and _number(record["fields"].get("goal_dist"))]
    goal = printed_goals[-1] if printed_goals else None
    if goal and (goal["event_index"] is None or _one_return(events[goal["event_index"]], goal["kind"]) is None):
        goal = None
    def position(source):
        return (source.get("message_index", -1), 0 if source.get("content_field") == "stdout" else 1,
                source.get("span", [-1])[0])
    if goal and any(issue.get("kind") in {"State", "EcmState"}
                    and issue["reason"] in {"invalid_repr", "truncated_repr"}
                    and position(issue["source"]) > position(goal["source"]) for issue in diagnostics):
        goal = None
    summary = {"case_id": identity["case_id"], "environment_success": outcome["environment_success"],
        "status": outcome["status"], "env_steps": outcome["env_steps"],
        "steps_left": outcome["max_episode_steps"] - outcome["env_steps"] if type(outcome["env_steps"]) is int else None,
        "goal_dist": goal["fields"]["goal_dist"] if goal else None,
        "goal_dist_step": goal["fields"].get("step") if goal else None,
        "exception_classes": sorted({e["exception_class"] for e in exceptions} |
                                    {e["exception_class"] for e in events if e["exception_class"]}),
        "ended_cell": max(cells) if cells else None,
        "primary_signature": {k: signatures[0][k] for k in ("kind", "arm")} if signatures else None}
    result = {"schema": VERSION, "identity": identity, "outcome": outcome, "summary": summary,
        "source_hashes": copy.deepcopy(source_hashes), "events": events, "printed_records": records,
        "exceptions": exceptions, "signatures": signatures, "diagnostics": diagnostics,
        "goal_dist_source": goal["field_sources"]["goal_dist"] if goal else None}
    result["feedback_sha256"] = digest(result)
    return result


def verify_feedback(feedback):
    _need(type(feedback) is dict and feedback.get("schema") == VERSION, "unsupported feedback")
    _need(feedback.get("feedback_sha256") == digest({k: v for k, v in feedback.items() if k != "feedback_sha256"}),
          "feedback hash mismatch")
    validate_identity(feedback["identity"])
    _validate_outcome(feedback["outcome"])
    _need(feedback["summary"].get("case_id") == feedback["identity"]["case_id"]
          and feedback["summary"].get("environment_success") is feedback["outcome"]["environment_success"]
          and feedback["summary"].get("status") == feedback["outcome"]["status"], "feedback summary contradicts identity/outcome")


def load_public_feedback(folder, identity, outcome, *, message_file="native_replay/messages.json"):
    """Read ONLY explicit public files. Outcome/identities come from caller audit.

    No directory enumeration, result/initial JSON, card seed or host diagnostics
    is read. Symlinks escaping the episode directory are refused.
    """
    _need(message_file in {"native_replay/messages.json", "runtime/messages.json"}, "not a public message path")
    root = Path(folder).resolve()
    def read(relative):
        requested = root / relative
        path = requested.resolve()
        _need(path.is_relative_to(root) and path == requested, "public file escapes whitelist or is a symlink")
        return path.read_bytes()
    raw_messages, raw_calls = read(message_file), read("calls.jsonl")
    messages = json.loads(raw_messages)
    calls = [json.loads(line) for line in raw_calls.splitlines() if line.strip()]
    return extract_feedback(identity, outcome, messages, calls, source_hashes={
        "messages": hashlib.sha256(raw_messages).hexdigest(), "calls": hashlib.sha256(raw_calls).hexdigest()})


def initial_features(feedback, *, source_bundle_sha256, paid_artifact_sha256):
    """Freeze step-0 PUBLIC B0 features; later policy versions may reuse them."""
    verify_feedback(feedback)
    task = feedback["identity"]["task"]
    _need(task in PSM_TASKS, "v2 features are defined for the three PSM tasks only")
    _need(feedback["outcome"]["audited"] is True, "features require an audited paid source episode")
    for value in (source_bundle_sha256, paid_artifact_sha256):
        _need(type(value) is str and _SHA.fullmatch(value), "invalid feature provenance hash")
    events = feedback["events"]
    first_motion = next((e["index"] for e in events if e["stateful"] is True), len(events))
    blocks, sources, diagnostics = {}, {}, []
    for arm in range(1 if task == "PegTransfer" else 2):
        records = [r for r in feedback["printed_records"] if r["kind"] == "State" and r["complete"]
                   and r["event_index"] is not None and r["event_index"] < first_motion
                   and r["fields"].get("step") == 0 and r["fields"].get("arm") == arm]
        state = records[0] if records and len({digest(r["fields"]) for r in records}) == 1 else None
        if state is None:
            diagnostics.append({"arm": arm, "reason": "initial_public_state_missing_or_conflicting"})
        values = state["fields"] if state else {}
        scale, tip = values.get("world_scale"), values.get("tip_pos")
        for point in ("grasp_point", "place_point"):
            target = values.get(point)
            for axis in range(3):
                name = f"arm{arm}:{point}:{axis}"
                valid = (_number(scale) and scale > 0 and type(tip) is list and len(tip) == 3
                         and type(target) is list and len(target) == 3 and _number(tip[axis]) and _number(target[axis]))
                blocks[name] = {"kind": "linear", "value": max(-1.0, min(1.0, (target[axis] - tip[axis]) / (0.10 * scale)))} if valid else None
                sources[name] = copy.deepcopy(state["source"]) if valid else None
        yaw = values.get("object_yaw")
        name = f"arm{arm}:object_yaw"
        blocks[name] = {"kind": "circular", "value": [math.sin(yaw), math.cos(yaw)]} if _number(yaw) else None
        sources[name] = copy.deepcopy(state["source"]) if _number(yaw) else None
    identity = feedback["identity"]
    result = {"schema": "repair-public-initial-features-v2", "task": task, "case_id": identity["case_id"],
        "environment_identity": identity["environment_identity"], "initial_identity": identity["initial_identity"],
        "source_policy_sha256": identity["policy_sha256"], "source_bundle_sha256": source_bundle_sha256,
        "paid_artifact_sha256": paid_artifact_sha256, "feedback_sha256": feedback["feedback_sha256"],
        "blocks": blocks, "sources": sources, "diagnostics": diagnostics}
    result["features_sha256"] = digest(result)
    return result


def trace_window(feedback):
    verify_feedback(feedback)
    events = feedback["events"]
    last = {e["index"] for e in events[-2:]}
    signature = feedback["signatures"][0] if feedback["signatures"] else None
    center = signature["event_index"] if signature else None
    if feedback["outcome"]["environment_success"] is True:
        selected = last
    elif center is None:
        selected = {e["index"] for e in events[-7:]}
    else:
        selected = {e["index"] for e in events if abs(e["index"] - center) <= 3} | last
    protected = last | ({int(center)} if center is not None and int(center) in selected else set())
    return {"event_indices": sorted(selected), "protected_indices": sorted(protected), "primary_event": center,
            "omitted_indices": [e["index"] for e in events if e["index"] not in selected],
            "source_feedback_sha256": feedback["feedback_sha256"]}


def public_event(event):
    """Prompt projection omits host file paths, policy/scene hashes and clocks."""
    returns = []
    for kind in sorted({row["kind"] for row in event["returns"]}):
        row = _one_return(event, kind)
        returns.append({"kind": kind, "fields": copy.deepcopy(row["fields"]) if row else None,
                        "complete": row["complete"] if row else False,
                        "unknown_reason": None if row else "conflicting_public_outputs"})
    return {"primitive_index": event["index"], "cell_id": event["cell_id"],
        "primitive": event["primitive"], "arguments": copy.deepcopy(event["arguments"]),
        "summary": copy.deepcopy(event["summary"]), "step_before": event["step_before"], "step_after": event["step_after"],
        "public_returns": returns, "exception_class": event["exception_class"]}
