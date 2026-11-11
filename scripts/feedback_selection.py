"""Whole-event feedback selection from audited public execution profiles.

All selectors see the same examples. Contrastive pairing uses public initial
geometry and observed outcomes, not scenario labels or simulator internals.
"""
from __future__ import annotations

import copy
import json
import math

METHODS = ("tail", "uniform", "outcome", "contrast")
STATE_KEYS = ("arm", "step", "steps_left", "holding", "goal_dist", "jaw_opening", "success")
RESULT_KEYS = ("reached", "final_dist", "steps_used", "grasp_constraint", "jaws_blocked")


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def public_case(trace, success):
    first = trace[0]["before"]
    geometry = [float(x) / arm["world_scale"] for arm in first
                for key in ("tip_pos", "object_pos", "desired_goal")
                for x in (arm[key] or [])]
    events = []
    for event in trace:
        if event["name"] == "view_env_state":
            continue
        result = event.get("returned", {}).get("log", {}).get("result", {})
        events.append({"primitive": event["name"], "arguments": copy.deepcopy(event["arguments"]),
                       "outcome": {k: result[k] for k in RESULT_KEYS if k in result},
                       "before": [{k: arm[k] for k in STATE_KEYS} for arm in event["before"]],
                       "after": [{k: arm[k] for k in STATE_KEYS} for arm in event["after"]]})
    return {"success": bool(success), "geometry": geometry, "events": events}


def center(case):
    for index, event in enumerate(case["events"]):
        if event["outcome"].get("reached") is False and not any(a["success"] for a in event["after"]):
            return index
    return len(case["events"]) - 1


def uniform_order(length):
    """Farthest-point coverage, deterministic ties; both endpoints first."""
    if not length:
        return []
    chosen = [0]
    if length > 1:
        chosen.append(length - 1)
    while len(chosen) < length:
        chosen.append(max((i for i in range(length) if i not in chosen),
                          key=lambda i: (min(abs(i-j) for j in chosen), -i)))
    return chosen


def select(cases, method, cap=8192):
    if method not in METHODS or not cases or any(not c["events"] for c in cases):
        raise ValueError("unknown selector or empty traces")
    pool = [(i, j) for i, c in enumerate(cases) for j in range(len(c["events"]))]
    failure_ids = [i for i,c in enumerate(cases) if not c["success"]]
    success_ids = [i for i,c in enumerate(cases) if c["success"]]
    matches = []
    if method == "contrast":
        if not failure_ids or not success_ids:
            raise ValueError("contrast requires both observed outcomes")
        for i in failure_ids:
            candidates = [j for j in success_ids if len(cases[i]["geometry"]) == len(cases[j]["geometry"])]
            if not candidates:
                raise ValueError("no comparable public geometry")
            j = min(candidates, key=lambda j: (math.dist(cases[i]["geometry"], cases[j]["geometry"]), j))
            matches.append((i, j))
    if method == "tail":
        order = sorted(pool, key=lambda ij: (len(cases[ij[0]]["events"])-1-ij[1], ij[0]))
    elif method == "uniform":
        order = [pool[k] for k in uniform_order(len(pool))]
    elif method == "outcome":
        order = sorted(pool, key=lambda ij: (cases[ij[0]]["success"], abs(ij[1]-center(cases[ij[0]])), ij[0], ij[1]))
    else:
        order = []
        for offset in (0, -1, 1, -2, 2):
            for failed, good in matches:
                index = center(cases[failed]) + offset
                if not 0 <= index < len(cases[failed]["events"]):
                    continue
                order.append((failed, index))
                primitive = cases[failed]["events"][index]["primitive"]
                matching = [k for k,e in enumerate(cases[good]["events"]) if e["primitive"] == primitive]
                if matching:
                    order.append((good, min(matching, key=lambda k: (abs(k-index), k))))
        order += [pool[k] for k in uniform_order(len(pool))]
    payload = {"examples": [{"example": i, "success": c["success"], "available_events": len(c["events"])}
                            for i,c in enumerate(cases)], "events": []}
    # Same schema for all arms. Pair metadata is retained as provenance only;
    # examples and selected events are the model's complete feedback.
    if len(encode(payload)) > cap:
        raise ValueError("case summaries exceed feedback cap")
    selected = []
    seen = set()
    for i,j in order:
        if (i,j) in seen:
            continue
        seen.add((i,j))
        row = {"example": i, "event": j, **copy.deepcopy(cases[i]["events"][j])}
        payload["events"].append(row)
        if len(encode(payload)) > cap:
            payload["events"].pop()
        else:
            selected.append((i,j))
    # Restore execution order so the only treatment is evidence selection.
    payload["events"].sort(key=lambda r: (r["example"], r["event"]))
    return payload, {"method": method, "cap_utf8_bytes": cap, "used_utf8_bytes": len(encode(payload)),
                     "selected": sorted(selected), "matches": matches,
                     "available_events": len(pool), "selected_events": len(selected)}
