"""Preserve the entire native response sequence while scaling PSM move limits."""
import ast
import copy
import json

from scripts.efficiency_parameters import SpeedMultiplier
from repro.offline.bundle import verify_runtime as verify_original
from repro.cohort.bundle import verify_runtime as verify_cohort, SCHEMA as COHORT_SCHEMA

ECM_TASKS = frozenset(("ECMReach", "MisOrient", "StaticTrack", "ActiveTrack"))


def verify_source(bundle):
    (verify_cohort if bundle.get("schema") == COHORT_SCHEMA else verify_original)(bundle)


def parameterize(responses, task, factor):
    if factor not in (1.0, 1.3):
        raise ValueError("only the screened 1.30 factor is supported")
    result = copy.deepcopy(responses)
    changes = 0
    if task in ECM_TASKS or factor == 1.0:
        return result, changes
    for message in result:
        for call in message.get("tool_calls", []):
            if call["function"]["name"] != "python":
                continue
            args = json.loads(call["function"]["arguments"])
            transform = SpeedMultiplier(factor)
            tree = transform.visit(ast.parse(args["code"]))
            args["code"] = ast.unparse(ast.fix_missing_locations(tree))
            call["function"]["arguments"] = json.dumps(args, ensure_ascii=False)
            changes += transform.changed_calls
    return result, changes


POLICIES = {
    "p0": (1.0, "fixed", "long", 0),
    "speed": (1.3, "fixed", "long", 0),
    "recover": (1.0, "local_contract", "guarded", 0),
    "fusion": (1.3, "local_contract", "guarded", 0),
    "simple": (1.3, "local_flags", "guarded", 0),
    "hybrid": (1.3, "hybrid_contract", "guarded", 2),
    "hybrid_flags": (1.3, "hybrid_flags", "guarded", 2),
    "periodic": (1.3, "periodic", "guarded", 2),
    "trigger": (1.3, "trigger_flags", "guarded", 2),
    "online": (1.0, "online", "long", 4),
}


def configuration(task, policy):
    factor, method, blocks, calls = POLICIES[policy]
    # The screened grasp/contact mechanism operates on PSM primitives. ECM
    # execution remains explicitly unchanged; it is still measured and scored.
    if task in ECM_TASKS and policy != "online":
        return {"factor":1.0, "method":"fixed", "blocks":"long", "model_call_cap":0,
                "applicability":"unchanged_ecm_program"}
    return {"factor":factor, "method":method, "blocks":blocks, "model_call_cap":calls,
            "applicability":"native_online" if policy == "online" else "psm_program"}
