"""Preserve native order while checking before and after contact operations."""
import ast
import json

from repro.adaptive.blocks import segment as original_segment, motion_calls, contact_boundary, response
from repro.offline.identity import digest


def segment(responses, mode):
    if mode!="guarded":
        return original_segment(responses,mode)
    pieces,mapping=original_segment(responses,"short")
    result,provenance,pending=[],[],[]
    moves=0

    def flush():
        nonlocal pending,moves
        if not pending:
            return
        code="\n".join(item[0] for item in pending)
        result.append(response(code,"guarded_"+digest(code)[:20]))
        provenance.append({"source_statements":[item[1] for item in pending],"block_sha256":digest(code)})
        pending=[]
        moves=0

    for message,source in zip(pieces,mapping):
        calls=message.get("tool_calls",[])
        if len(calls)!=1 or calls[0]["function"]["name"]!="python":
            flush()
            result.append(message)
            provenance.append(source)
            continue
        code=json.loads(calls[0]["function"]["arguments"])["code"]
        tree=ast.parse(code)
        found=[call for statement in tree.body for call in motion_calls(statement)]
        contact=contact_boundary(found)
        # Keep a new source cell as a boundary, preserving its exception scope.
        if pending and pending[-1][1]["source_response"]!=source["source_response"]:
            flush()
        if contact:
            flush()
        pending.append((code,source))
        moves+=len(found)
        if contact or moves>=2:
            flush()
    flush()
    return result,provenance
