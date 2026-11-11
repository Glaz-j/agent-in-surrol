"""Causal, query-only candidate selection for a frozen development result matrix.

The selector never receives unqueried outcomes. This is an offline replay of
evaluation allocation, not a claim of already saved wall time in the campaign.
"""
import math
import random

METHODS = ("uniform", "random", "halving")


def utility(result):
    # Failure has no speed reward. Success dominates the entire [0,50] range.
    return (1.0 - .01 * result["env_steps"] / 50) if result["success"] else 0.0


def select(candidates, scenes, budget, method, query, seed=0):
    if method not in METHODS or not candidates or not scenes or budget < len(candidates):
        raise ValueError("nonempty pool/scenes and one query per candidate required")
    if len(set(candidates)) != len(candidates) or len(set(scenes)) != len(scenes):
        raise ValueError("duplicate candidate/scene")
    budget = min(budget, len(candidates)*len(scenes))
    observed = {candidate: {} for candidate in candidates}
    ledger = []

    def ask(candidate, scene):
        if scene in observed[candidate] or len(ledger) >= budget:
            return False
        result = query(candidate, scene)
        if type(result["success"]) is not bool or not 0 <= result["env_steps"] <= 50:
            raise ValueError("invalid observed outcome")
        observed[candidate][scene] = utility(result)
        ledger.append({"candidate": candidate, "scene": scene, "success": result["success"],
                       "env_steps": result["env_steps"]})
        return True

    def rank(pool):
        return sorted(pool, key=lambda c: (-sum(observed[c].values()) / max(1, len(observed[c])),
                                          -len(observed[c]), c))

    # All arms start with the same first scene for every candidate.
    for candidate in candidates:
        ask(candidate, scenes[0])
    if method == "uniform":
        for scene in scenes[1:]:
            for candidate in candidates:
                ask(candidate, scene)
        eligible = candidates
    elif method == "random":
        pairs = [(c,s) for c in candidates for s in scenes[1:]]
        random.Random(seed).shuffle(pairs)
        for c,s in pairs:
            ask(c,s)
        eligible = candidates
    else:
        active = list(candidates)
        # Allocate equal scene prefixes within every elimination round.
        stages = max(1, math.ceil(math.log2(len(active))))
        per_stage = max(len(candidates), budget // stages)
        seen_target = 0
        for stage in range(stages):
            seen_target = min(len(scenes), max(seen_target+1, per_stage // len(active)))
            for scene in scenes[:seen_target]:
                for candidate in active:
                    ask(candidate, scene)
            # Never compare partially completed scene prefixes for elimination.
            if len({tuple(observed[c]) for c in active}) != 1:
                break
            if len(ledger) >= budget:
                break
            active = rank(active)[:max(1, math.ceil(len(active)/2))]
        eligible = active
        # Complete remaining survivors within cap. It can intentionally stop
        # below the cap once all survivors have every available scene.
        for scene in scenes:
            for candidate in active:
                ask(candidate, scene)
    ordered = rank(eligible)
    return {"selected": ordered[0], "queries": len(ledger), "budget_cap": budget,
            "method": method, "seed": seed, "eligible": ordered, "ledger": ledger}
