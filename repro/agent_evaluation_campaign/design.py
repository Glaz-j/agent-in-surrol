"""Build the complete 2,700-episode matrix without opening any environment."""
from __future__ import annotations
from collections import Counter
import random

from repro.agent_evaluation import METHODS, EFFORTS
from repro.paired.suite import TASKS

SCHEDULE_SEED = 2026111703
PANEL_COUNTS = {"B0": 1500, "B1": 500, "B2": 500, "B3": 200}


def build_cases(seeds, gain, *, schedule_seed=SCHEDULE_SEED):
    seeds = list(seeds)
    if len(seeds) != 10 or len(set(seeds)) != 10 or any(type(s) is not int or s < 0 for s in seeds):
        raise ValueError("exactly ten distinct nonnegative scene seeds required")
    if gain not in (.5, .75):
        raise ValueError("use the independently selected calibration gain")
    rng = random.Random(schedule_seed)
    cases = []
    for panel in PANEL_COUNTS:
        selected = seeds[:2] if panel == "B3" else seeds
        scenes = [(task, seed) for task in TASKS for seed in selected]
        rng.shuffle(scenes)
        configurations = ([(method, effort, 0) for method in METHODS for effort in EFFORTS] if panel == "B0"
                          else [(method, "high", repeat) for method in METHODS
                                for repeat in ((1, 2) if panel == "B3" else (0,))])
        rng.shuffle(configurations)
        for scene_order, (task, seed) in enumerate(scenes):
            # Cyclic rotation balances serial positions across the fixed scene blocks.
            offset = scene_order % len(configurations)
            ordered = configurations[offset:] + configurations[:offset]
            for position, (method, effort, repeat) in enumerate(ordered):
                case = {"id": f"{panel}_{task}_s{seed}_{method}_{effort}_r{repeat}",
                        "panel": panel, "task": task, "seed": seed, "method": method,
                        "effort": effort, "repetition": repeat, "split": "formal",
                        "condition": {"B0": "clean", "B1": "rewrite", "B2": "attenuation", "B3": "clean"}[panel],
                        "scene_block": scene_order, "serial_position": position}
                if panel == "B1":
                    case["language_variant"] = (TASKS.index(task) + seeds.index(seed)) % 2
                if panel == "B2":
                    case["attenuation_gain"] = gain
                cases.append(case)
    validate_cases(cases, seeds, gain)
    return cases


def validate_cases(cases, seeds, gain):
    if Counter(c["panel"] for c in cases) != PANEL_COUNTS or len({c["id"] for c in cases}) != 2700:
        raise ValueError("formal matrix size or identifiers changed")
    for panel, count in PANEL_COUNTS.items():
        rows = [c for c in cases if c["panel"] == panel]
        selected = seeds[:2] if panel == "B3" else seeds
        efforts = EFFORTS if panel == "B0" else ("high",)
        repeats = (1, 2) if panel == "B3" else (0,)
        expected = {(task, seed, method, effort, repeat) for task in TASKS for seed in selected
                    for method in METHODS for effort in efforts for repeat in repeats}
        if len(rows) != count or {(c["task"], c["seed"], c["method"], c["effort"], c["repetition"]) for c in rows} != expected:
            raise ValueError("unpaired or missing formal configuration")
        for case in rows:
            condition = {"B0": "clean", "B1": "rewrite", "B2": "attenuation", "B3": "clean"}[panel]
            if case["split"] != "formal" or case["condition"] != condition:
                raise ValueError("panel intervention changed")
            if panel == "B1" and case.get("language_variant") != (TASKS.index(case["task"]) + seeds.index(case["seed"])) % 2:
                raise ValueError("language assignment changed")
            if panel == "B2" and case.get("attenuation_gain") != gain:
                raise ValueError("calibration gain changed")


def batches(cases, episodes_per_batch=30):
    if episodes_per_batch != 30:
        raise ValueError("registered batch size is 30 episodes")
    result = []
    for panel in PANEL_COUNTS:
        indices = [i for i, case in enumerate(cases) if case["panel"] == panel]
        for start in range(0, len(indices), episodes_per_batch):
            selected = indices[start:start + episodes_per_batch]
            result.append({"id": f"batch_{len(result):03d}_{panel}", "panel": panel,
                           "indices": selected, "max_client_requests": 100 * len(selected),
                           "max_dispatches": 3, "max_total_reported_tokens": 9000000,
                           "reported_tokens_stop_after_episode": 3000000,
                           "max_wall_s": 7200, "outer_episode_deadline_s": 960})
    return result
