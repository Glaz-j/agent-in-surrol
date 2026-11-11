"""Split recorded Python at top-level statement boundaries, never inside a call.

This transformation is deliberately limited: compound statements/functions stay
atomic. It does not provide arbitrary Python continuation or thread interruption.
"""
import ast
import copy
import json

from repro.offline.identity import digest


def response(code, identifier):
    return {"role": "assistant", "content": None, "tool_calls": [{
        "id": identifier, "type": "function", "function": {
            "name": "python", "arguments": json.dumps({"code": code}, ensure_ascii=False)}}]}


def motion_calls(statement):
    return [node for node in ast.walk(statement) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "robo" and node.func.attr in ("move_to", "move_to_both", "set_gripper", "home")]


def contact_boundary(calls):
    for call in calls:
        if call.func.attr in ("set_gripper", "move_to_both"):
            return True
        grip = next((kw.value for kw in call.keywords if kw.arg == "gripper"), None)
        if grip is None and len(call.args) > 1:
            grip = call.args[1]
        try:
            if grip is not None and ast.literal_eval(grip) < 0:
                return True
        except (ValueError, TypeError):
            return True
    return False


def segment(responses, mode):
    if mode not in ("long", "short", "adaptive"):
        raise ValueError("unknown block mode")
    if mode == "long":
        return copy.deepcopy(responses), [{"source_response": i, "original": True} for i in range(len(responses))]
    result, provenance = [], []
    for response_index, message in enumerate(responses):
        calls = message.get("tool_calls", [])
        if len(calls) != 1 or calls[0]["function"]["name"] != "python":
            result.append(copy.deepcopy(message))
            provenance.append({"source_response": response_index, "original": True})
            continue
        code = json.loads(calls[0]["function"]["arguments"])["code"]
        tree = ast.parse(code)
        # Future imports require a shared compilation unit, and module-level
        # docstrings can alter __doc__; neither appears in the frozen P0 source.
        if any(isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in tree.body):
            raise ValueError("future imports cannot be segmented")
        groups, pending, moves = [], [], 0
        for statement in tree.body:
            found = motion_calls(statement)
            pending.append(statement)
            moves += len(found)
            if mode == "short" or contact_boundary(found) or moves >= 2:
                groups.append(pending)
                pending, moves = [], 0
        if pending:
            groups.append(pending)
        for group in groups:
            block_code = ast.unparse(ast.Module(body=group, type_ignores=[]))
            identifier = "block_" + digest({"source": response_index, "code": block_code})[:20]
            result.append(response(block_code, identifier))
            provenance.append({"source_response": response_index, "original": False,
                               "source_code_sha256": digest(code), "first_line": group[0].lineno,
                               "last_line": group[-1].end_lineno, "block_sha256": digest(block_code)})
    return result, provenance
