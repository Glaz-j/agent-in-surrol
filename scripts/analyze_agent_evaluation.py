"""Registered descriptive and paired analyses of independently audited formal batches.

No simulator or model calls. Partial runs require --interim; confirmatory tests
are withheld until the full registered matrix is audited.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.aggregate_agent_evaluation_campaign import aggregate

METHODS = ("direct", "react", "cap", "codeact", "pyrua")
EFFORTS = ("low", "medium", "high")
RNG_SEED = 2026111707
DRAWS = 10000
USAGE = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")
METRICS = ("requests", "uncached_input_tokens", "cached_input_tokens", "output_tokens",
           "reasoning_output_tokens", "request_wait_s", "protocol_return_time_s", "process_wall_s",
           "physical_success_time_s")


def exact_mcnemar(b, c):
    """Two-sided conditional binomial test on discordant pairs."""
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2**n) if n else 1.0


def holm(values):
    order = sorted(range(len(values)), key=values.__getitem__)
    adjusted, previous = [None] * len(values), 0.0
    for rank, index in enumerate(order):
        previous = max(previous, min(1.0, (len(values) - rank) * values[index]))
        adjusted[index] = previous
    return adjusted


def wilson(successes, n):
    if not n:
        return None
    z = 1.959963984540054
    p, d = successes / n, 1 + z*z/n
    centre = (p + z*z/(2*n)) / d
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return [max(0.0, centre-half), min(1.0, centre+half)]


def summary(values):
    known = [float(v) for v in values if v is not None]
    return {"observed": len(known), "unknown": len(values)-len(known),
            "known_sum": sum(known), "mean_observed": float(np.mean(known)) if known else None,
            "median_observed": float(np.median(known)) if known else None,
            "p90_observed": float(np.quantile(known, .9)) if known else None}


def metric(row, name):
    if name in USAGE:
        item = row["usage"][name]
        return item["known_sum"] if item["unknown_records"] == 0 else None
    if name == "uncached_input_tokens":
        inp, cache = metric(row, "input_tokens"), metric(row, "cached_input_tokens")
        return inp-cache if inp is not None and cache is not None else None
    if name == "requests":
        return row["requests"]
    if name == "request_wait_s":
        waits = row.get("request_wait_s")
        return waits["known_sum"] if waits is not None and waits["unknown_records"] == 0 else None
    if name == "process_wall_s":
        return row["process"].get("wall_s")
    timing = row.get("timing") or {}
    if name == "physical_success_time_s":
        return timing.get("environment_verdict_time_s") if row["native_success"] is True else None
    return timing.get(name)


def stratified_difference(pairs, getter, draws=DRAWS):
    """Resample paired scene differences within each fixed task; no task resampling."""
    strata = defaultdict(list)
    for left, right in pairs:
        a, b = getter(left), getter(right)
        if a is not None and b is not None:
            strata[left["case"]["task"]].append(float(a)-float(b))
    n = sum(map(len, strata.values()))
    if not n:
        return {"pairs": 0, "excluded_pairs": len(pairs), "mean_difference": None, "ci95": None,
                "pairs_per_task": {}}
    rng, boot = np.random.default_rng(RNG_SEED), np.zeros(draws)
    for task in sorted(strata):
        values = np.asarray(strata[task])
        boot += values[rng.integers(len(values), size=(draws, len(values)))].sum(axis=1) / n
    return {"pairs": n, "excluded_pairs": len(pairs)-n,
            "pairs_per_task": {k: len(v) for k, v in sorted(strata.items())},
            "mean_difference": sum(map(sum, strata.values()))/n,
            "ci95": np.quantile(boot, [.025, .975]).tolist()}


def select(rows, key):
    panel, method, effort = key
    return {(r["case"]["task"], r["case"]["seed"]): r for r in rows
            if (r["case"]["panel"], r["case"]["method"], r["case"]["effort"]) == key}


def contrasts():
    for effort in EFFORTS:
        for method in METHODS[:-1]:
            yield "framework", ("B0", "pyrua", effort), ("B0", method, effort)
    for method in METHODS:
        yield "effort", ("B0", method, "low"), ("B0", method, "high")
    for panel in ("B1", "B2"):
        for method in METHODS:
            yield "robustness", (panel, method, "high"), ("B0", method, "high")


def paired_comparisons(rows):
    results = []
    for family, left, right in contrasts():
        a, b = select(rows, left), select(rows, right)
        keys = sorted(a.keys() & b.keys())
        pairs = [(a[k], b[k]) for k in keys]
        wins = sum(x["native_success"] is True and y["native_success"] is not True for x, y in pairs)
        losses = sum(y["native_success"] is True and x["native_success"] is not True for x, y in pairs)
        success = stratified_difference(pairs, lambda r: int(r["native_success"] is True))
        valid = [(x, y) for x, y in pairs if x["native_success"] is not None and y["native_success"] is not None]
        valid_wins = sum(x["native_success"] and not y["native_success"] for x, y in valid)
        valid_losses = sum(y["native_success"] and not x["native_success"] for x, y in valid)
        results.append({"family": family, "left": left, "right": right, "direction": "left minus right",
                        "paired_instances": len(pairs), "left_only_instances": len(a.keys()-b.keys()),
                        "right_only_instances": len(b.keys()-a.keys()), "left_only_success": wins,
                        "right_only_success": losses, "success_difference": success,
                        "endpoint": "confirmed completion among all attempted pairs; unknown is unconfirmed",
                        "exact_mcnemar_p": exact_mcnemar(wins, losses),
                        "known_native_verdict_sensitivity": {"pairs": len(valid),
                            "left_only_success": valid_wins, "right_only_success": valid_losses,
                            "difference": (valid_wins-valid_losses)/len(valid) if valid else None},
                        "resources_and_time": {name: stratified_difference(pairs, lambda r, n=name: metric(r, n))
                                               for name in METRICS},
                        "physical_time_scope": "jointly successful pairs with observed completion time"})
    for family in ("framework", "effort", "robustness"):
        members = [r for r in results if r["family"] == family]
        for row, p in zip(members, holm([r["exact_mcnemar_p"] for r in members])):
            row["holm_adjusted_p"] = p
    return results


def repetitions(rows):
    baseline = {(r["case"]["method"], r["case"]["task"], r["case"]["seed"]): r
                for r in rows if r["case"]["panel"] == "B0" and r["case"]["effort"] == "high"}
    grouped = defaultdict(dict)
    for row in rows:
        c = row["case"]
        if c["panel"] == "B3":
            key = c["method"], c["task"], c["seed"]
            if c["repetition"] in grouped[key]:
                raise ValueError("duplicate generation repeat")
            grouped[key][c["repetition"]] = row
    scenes = []
    for key, repeats in sorted(grouped.items()):
        slots = [baseline.get(key), repeats.get(1), repeats.get(2)]
        pattern = "".join("-" if r is None else "?" if r["native_success"] is None
                          else "1" if r["native_success"] else "0" for r in slots)
        scenes.append({"method": key[0], "task": key[1], "seed": key[2], "pattern": pattern,
                       "attempts": sum(r is not None for r in slots),
                       "successes": sum(r is not None and r["native_success"] is True for r in slots)})
    groups = []
    for method in METHODS:
        selected = [s for s in scenes if s["method"] == method]
        observed = [s for s in selected if "-" not in s["pattern"] and "?" not in s["pattern"]]
        groups.append({"method": method, "planned_scenes": 20, "available_scenes": len(selected),
                       "complete_known_triplets": len(observed),
                       "patterns": dict(Counter(s["pattern"] for s in selected)),
                       "inconsistent_known_triplets": sum("0" in s["pattern"] and "1" in s["pattern"] for s in observed),
                       "mean_success_complete_known_triplets": sum(s["successes"] for s in observed)/(3*len(observed)) if observed else None})
    return {"scenes": scenes, "groups": groups}


def mechanism_activity(rows, method):
    """Describe recorded mechanism use, preserving unknown and inapplicable counts."""
    roles = defaultdict(int)
    helper_episodes = 0
    think = []
    for row in rows:
        counts = row["roles"]
        if (not isinstance(counts, dict)
                or any(type(v) is not int or v < 0 for v in counts.values())
                or sum(counts.values()) != row["requests"]):
            raise ValueError("request-role accounting differs")
        for role, count in counts.items():
            roles[role] += count
        helper_episodes += counts.get("helper_generation", 0) > 0
        value = row.get("explicit_think_actions")
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("invalid explicit-think count")
        if method == "react" and value is not None:
            think.append(value)
        elif method != "react" and value is not None:
            raise ValueError("explicit-think count on another interface")
    applicable = method == "react"
    return {"request_roles": dict(sorted(roles.items())),
            "helper_generation_requests": roles.get("helper_generation", 0),
            "episodes_using_helper_generation": helper_episodes,
            "explicit_think": {"applicable": applicable,
                "known_sum": sum(think) if applicable else None,
                "observed_episodes": len(think),
                "unknown_episodes": len(rows)-len(think) if applicable else 0,
                "zero_action_episodes": sum(v == 0 for v in think),
                "positive_action_episodes": sum(v > 0 for v in think)},
            "interpretation": "Recorded request roles and visible planning actions; not internal model reasoning. Mechanism availability does not imply use. Missing ReAct counts are not zero; explicit planning is inapplicable to other interfaces."}


def analyze(report):
    rows, groups, tasks, curves = report["rows"], [], [], []
    if len({r["case"]["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate audited case")
    for g in report["groups"]:
        key = g["panel"], g["method"], g["effort"]
        selected = [r for r in rows if (r["case"]["panel"], r["case"]["method"], r["case"]["effort"]) == key]
        n, s = len(selected), sum(r["native_success"] is True for r in selected)
        task_counts = defaultdict(list)
        for row in selected:
            task_counts[row["case"]["task"]].append(int(row["native_success"] is True))
        entry = {**g, "success_rate": s/n if n else None, "wilson95_descriptive": wilson(s, n),
                 "observed_task_count": len(task_counts),
                 "observed_task_macro_success": float(np.mean([np.mean(v) for v in task_counts.values()])) if task_counts else None,
                 "full_ten_task_macro_success": float(np.mean([np.mean(v) for v in task_counts.values()])) if len(task_counts) == 10 else None,
                 "time_and_requests": {k: summary([metric(r, k) for r in selected])
                                       for k in ("requests", "request_wait_s", "protocol_return_time_s", "process_wall_s", "physical_success_time_s")},
                 "conditional_time_note": "physical time summaries include successes only; unknown includes failures",
                 "mechanism_activity": mechanism_activity(selected, key[1]),
                 "usage_per_confirmed_completion": {k: g["usage"][k]["known_sum"]/s
                         if s and g["usage"][k]["unknown_records"] == 0 else None for k in USAGE}}
        groups.append(entry)
        for task in sorted({r["case"]["task"] for r in selected}):
            tr = [r for r in selected if r["case"]["task"] == task]
            ts = sum(r["native_success"] is True for r in tr)
            tasks.append({"panel": key[0], "method": key[1], "effort": key[2], "task": task,
                          "attempted": len(tr), "successes": ts, "success_rate": ts/len(tr),
                          "unknown_verdicts": sum(r["native_success"] is None for r in tr)})
        for t in range(0, 901, 5):
            completed = sum((v := metric(r, "physical_success_time_s")) is not None and v <= t for r in selected)
            curves.append({"panel": key[0], "method": key[1], "effort": key[2], "seconds": t,
                           "attempted": n, "confirmed_by_threshold": completed,
                           "fraction": completed/n if n else None})
    return {"schema": "surrol-agent-evaluation-analysis-v1", "protocol_sha256": report["protocol_sha256"],
            "full_matrix_audited": report["full_matrix_audited"], "audited_episodes": len(rows),
            "planned_episodes": report["planned_episodes"], "rng_seed": RNG_SEED, "bootstrap_draws": DRAWS,
            "bootstrap_scope": "paired scene resampling within fixed tasks; not unseen-task inference",
            "ceiling_note": "degenerate paired intervals do not establish equivalence or noninferiority",
            "interim_note": None if report["full_matrix_audited"] else "incomplete suite; confirmatory comparisons withheld",
            "groups": groups, "task_table": tasks, "completion_curves": curves,
            "paired_comparisons": paired_comparisons(rows) if report["full_matrix_audited"] else [],
            "generation_stability": repetitions(rows),
            "batch_provenance": report["batches"],
            "analysis_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def csv_write(path, rows):
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol", type=Path, required=True)
    p.add_argument("--releases", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--interim", action="store_true")
    args = p.parse_args()
    report = aggregate(args.protocol, args.releases)
    if not report["full_matrix_audited"] and not args.interim:
        raise SystemExit("Full registered matrix is incomplete; use --interim for labeled descriptive output.")
    result = analyze(report)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "analysis.json").write_bytes((json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf-8"))
    csv_write(args.out / "task_success.csv", result["task_table"])
    csv_write(args.out / "completion_curves.csv", result["completion_curves"])
    csv_write(args.out / "generation_triplets.csv", result["generation_stability"]["scenes"])
    activity = []
    for g in result["groups"]:
        a = g["mechanism_activity"]
        activity.append({**{k: g[k] for k in ("panel", "method", "effort", "attempted")},
            "request_roles": json.dumps(a["request_roles"], sort_keys=True),
            "helper_generation_requests": a["helper_generation_requests"],
            "episodes_using_helper_generation": a["episodes_using_helper_generation"],
            **{"explicit_think_"+k: v for k, v in a["explicit_think"].items()}})
    csv_write(args.out / "mechanism_activity.csv", activity)
    table = []
    for g in result["groups"]:
        r = {k: g[k] for k in ("panel", "method", "effort", "planned", "attempted", "confirmed_native_successes", "unknown_native_verdicts", "infrastructure_failures", "requests", "success_rate")}
        for name in USAGE:
            r[name+"_known_sum"] = g["usage"][name]["known_sum"]
            r[name+"_unknown_records"] = g["usage"][name]["unknown_records"]
        for name, values in g["time_and_requests"].items():
            for field in ("observed", "unknown", "median_observed", "p90_observed"):
                r[name+"_"+field] = values[field]
        table.append(r)
    csv_write(args.out / "configuration_summary.csv", table)
    print(json.dumps({"audited": len(report["rows"]), "full_matrix": report["full_matrix_audited"], "output": str(args.out)}))


if __name__ == "__main__":
    main()
