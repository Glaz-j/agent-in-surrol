"""Versioned prompt-only corrections, applied identically to both interfaces.

No backend, targeting primitive or success predicate is changed. See
docs/astra-bipeg-failure-analysis-20261107.md for the source audit.
"""
from dataclasses import replace
from . import CORRECTION_VERSION

OLD_CARD = "both blocks are on their target pegs"
NEW_CARD = "the tracked block reaches its target goal (the official XY and Z tolerances)"
OLD_KNOWLEDGE = (
    "`place_point` for this task adds `link1 - base` to `desired_goal`, because\n"
    "success is measured on the bar's `link1`, not on the peg."
)
NEW_KNOWLEDGE = (
    "`place_point` for this task adds `link1 - base` to `desired_goal` as an adapter\n"
    "targeting heuristic; the native success predicate measures the tracked object's base position."
)
OLD_ENTROPY = (
    "**The task is not reproducible.** `Trajectory(self.workspace_limits, seed=None)`\n"
    "calls `np.random.seed(None)`, i.e. it reseeds the *global* RNG from system\n"
    "entropy. Three resets with `seed=0` gave initial errors 45.5 px, 103.8 px and\n"
    "56.7 px. (`generate_trajectory` restores the RNG state at the end, so the 18\n"
    "distractor cubes are reproducible; only the trajectory and the target's start\n"
    "are not.) Consequence: the seed is nominal, and a result has to be reported as\n"
    '"k repetitions", not "n/10".'
)
NEW_ENTROPY = (
    "**This paired experiment fixes the target trajectory.** During host boot only,\n"
    "`np.random.seed(None)` is redirected to the recorded trajectory seed. Both\n"
    "interfaces use the same initial scene and complete B-spline trajectory, whose\n"
    "hashes are checked by the host. These host diagnostics are not policy inputs.\n"
    "The legacy unpinned task used system entropy; that does not describe this\n"
    "paired condition. The robot's primitives and physics are unchanged."
)
OLD_CAMERA = (
    "    The endoscope has NO jaws and NO image you can look at: every geometric\n"
    "    fact is a number in ``state()``.  It has four joints; what you can command"
)
NEW_CAMERA = (
    "    The endoscope has no jaws. State returns measured quantities; tracking\n"
    "    tasks also provide pixels through image/show. It has four joints; what you can command"
)


def correct_api_reference(robot: str, api: str, *, version: str = CORRECTION_VERSION):
    if version != CORRECTION_VERSION:
        raise ValueError(f"unreviewed prompt correction version: {version}")
    applied = []
    if robot == "surrol_ecm":
        if api.count(OLD_CAMERA) != 1:
            raise ValueError("ECM camera class documentation drifted; review and version the correction")
        api = api.replace(OLD_CAMERA, NEW_CAMERA)
        applied.append("ecm-tracking-camera-available")
    return api, applied


def correct_prompt_sources(card, knowledge: str, *, version: str = CORRECTION_VERSION):
    if version != CORRECTION_VERSION:
        raise ValueError(f"unreviewed prompt correction version: {version}")
    applied = []
    if card.robot == "surrol":
        if knowledge.count(OLD_KNOWLEDGE) != 1:
            raise ValueError("BiPeg knowledge text drifted; review and version the correction")
        knowledge = knowledge.replace(OLD_KNOWLEDGE, NEW_KNOWLEDGE)
        applied.append("bipeg-achieved-goal-is-object-base")
    if card.robot == "surrol_ecm":
        if knowledge.count(OLD_ENTROPY) != 1:
            raise ValueError("ActiveTrack entropy text drifted; review and version the correction")
        knowledge = knowledge.replace(OLD_ENTROPY, NEW_ENTROPY)
        applied.append("active-track-host-pinned-trajectory")
    if card.task == "BiPegTransfer":
        facts = dict(card.facts)
        if facts.get("success means") != OLD_CARD:
            raise ValueError("BiPeg task card drifted; review and version the correction")
        facts["success means"] = NEW_CARD
        card = replace(card, facts=facts)
        applied.append("bipeg-one-tracked-block")
    return card, knowledge, {"version": version, "applied": applied}
