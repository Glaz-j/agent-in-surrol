"""Freeze a small parameter-only baseline without any model requests.

Two predeclared speed multipliers per task, matched to the two generated
candidates per synthesis arm. No task-specific tuning or changed waypoints.
"""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.repair.candidate import SCHEMA, validate_candidate


class SpeedMultiplier(ast.NodeTransformer):
    def __init__(self, factor):
        self.factor = factor
        self.changed_calls = 0

    def visit_Call(self, node):
        self.generic_visit(node)
        if not (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "robo" and node.func.attr in ("move_to", "move_to_both")):
            return node
        keyword = next((kw for kw in node.keywords if kw.arg == "step_clip"), None)
        original = copy.deepcopy(keyword.value) if keyword else ast.parse("0.004 * robo.world_scale", mode="eval").body
        expression = ast.Call(func=ast.Name(id="min", ctx=ast.Load()), args=[
            ast.parse("0.01 * robo.world_scale", mode="eval").body,
            ast.BinOp(left=original, op=ast.Mult(), right=ast.Constant(self.factor))], keywords=[])
        if keyword:
            keyword.value = expression
        else:
            node.keywords.append(ast.keyword(arg="step_clip", value=expression))
        self.changed_calls += 1
        return node


def make_candidate(bundle, task, factor):
    policy = bundle["policies"][task]
    cells, changes = [], 0
    for message in policy["responses"]:
        for call in message.get("tool_calls", []):
            if call["function"]["name"] != "python":
                continue
            code = json.loads(call["function"]["arguments"])["code"]
            transform = SpeedMultiplier(factor)
            tree = transform.visit(ast.parse(code))
            cells.append({"title": f"Original cell {len(cells)+1}; speed multiplier {factor}",
                          "code": ast.unparse(ast.fix_missing_locations(tree))})
            changes += transform.changed_calls
    candidate = validate_candidate({"schema": SCHEMA, "task": task,
        "source_bundle_sha256": bundle["bundle_sha256"], "parent_policy_sha256": digest(policy),
        "cells": cells, "finish": {"status": "success", "summary": "Parameterized source program ended; backend determines outcome."}})
    return candidate, changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    bundle = read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    manifest = {"schema": "efficiency-parameters-v1", "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "source_bundle_sha256": bundle["bundle_sha256"], "model_calls": 0, "slots": [],
                "selection": "Two predeclared speed-only candidates per task, no outcome selection."}
    for task in ("NeedlePick", "PegTransfer", "BiPegTransfer"):
        for index, factor in enumerate((1.15, 1.30)):
            candidate, changes = make_candidate(bundle, task, factor)
            name = f"{task}_parameters_r{index}"
            write_new(args.out / f"{name}.json", candidate)
            manifest["slots"].append({"id": name, "task": task, "method": "parameters", "replicate": index,
                                      "factor": factor, "changed_calls": changes, "candidate_sha256": candidate["candidate_sha256"]})
    manifest["sha256"] = digest(manifest)
    write_new(args.out / "manifest.json", manifest)
    print(json.dumps({"candidates": len(manifest["slots"]), "model_calls": 0}))


if __name__ == "__main__":
    main()
