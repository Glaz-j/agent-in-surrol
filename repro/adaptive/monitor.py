"""Public-state heuristic baselines. Decisions are hypotheses, not learned values."""
from __future__ import annotations

import math

STATEFUL = {"move_to", "move_to_both", "set_gripper", "home"}


def latest_motion(events):
    return next((event for event in reversed(events) if event["name"] in STATEFUL), None)


def assess(events, states, *, progress):
    """Use only existing public fields; both baselines honor terminal success."""
    if states[0]["success"] or states[0]["truncated"]:
        return {"alarm": False, "reason": "terminal", "phase": "done"}
    event = latest_motion(events)
    if event is None:
        return {"alarm": False, "reason": "no_new_motion", "phase": "unknown"}
    if "exception_type" in event:
        return {"alarm": True, "reason": "primitive_exception", "phase": "unknown"}
    arguments = event["arguments"]
    outcome = event.get("returned", {}).get("log", {}).get("result", {})
    arm = int(arguments.get("arm", 0))
    before, after = event["before"][arm], states[arm]
    scale = after["world_scale"]
    if event["name"] == "set_gripper":
        # The API explicitly says attachment normally appears after lifting,
        # so an immediate holding=False is not a useful strong baseline alarm.
        return {"alarm": False, "reason": "await_next_motion", "phase": "grasp" if arguments.get("close") else "release"}
    outcomes = [outcome] if "reached" in outcome else [outcome.get("first", {}), outcome.get("second", {})]
    failures = [o for o in outcomes if o.get("reached") is False and not o.get("terminated") and not o.get("truncated")]
    if not failures:
        # Reached spatial target without an attached object after a closed lift.
        target = outcome.get("target_xyz")
        grip = arguments.get("gripper")
        lift = target is not None and target[2] > before["tip_pos"][2] + .002*scale and grip is not None and grip < 0
        object_gain = 0.0
        if before.get("object_pos") is not None and after.get("object_pos") is not None:
            object_gain = after["object_pos"][2] - before["object_pos"][2]
        alarm = bool(lift and not after["holding"] and (not progress or object_gain < .002*scale))
        return {"alarm": alarm, "reason": "lift_without_object" if alarm else "motion_complete", "phase": "lift" if lift else "transit"}
    failed = max(failures, key=lambda o: o.get("final_dist", 0))
    start_dist = math.dist(failed["target_xyz"], failed["start_xyz"])
    fraction = (start_dist-failed["final_dist"]) / max(start_dist, 1e-9)
    holding = any(s["holding"] for s in states)
    phase = "carry" if holding else "approach"
    alarm = True
    reason = "unreached"
    if progress and not holding and event["name"] == "move_to":
        grip = arguments.get("gripper")
        grasp = after.get("grasp_point")
        above_contact = grasp is not None and after["tip_pos"][2] > grasp[2] + .003*scale
        if grip is not None and grip >= 0 and fraction >= .25 and above_contact:
            alarm, reason = False, "progressing_above_contact"
    return {"alarm": alarm, "reason": reason, "phase": phase, "progress_fraction": fraction,
            "residual_world": failed["final_dist"], "failed_arm": int(failed.get("arm", arm))}


def retry_code(events, states, *, reserve_steps=2, cap=5):
    """Continue one unfinished target, bounded by remaining budget.

    Regrasp/handoff/geometry changes require another recovery mechanism. This
    conservative helper never opens a holding gripper or invents new targets.
    """
    event = latest_motion(events)
    if event is None or event["name"] != "move_to":
        return None
    args = event["arguments"]
    outcome = event.get("returned", {}).get("log", {}).get("result", {})
    if outcome.get("reached") is not False or outcome.get("terminated") or outcome.get("truncated"):
        return None
    arm = int(args.get("arm", 0))
    state = states[arm]
    speed = args.get("step_clip") or .004*state["world_scale"]
    required = max(1, math.ceil(outcome["final_dist"] / speed))
    available = min(cap, state["steps_left"]-reserve_steps)
    if required > available:
        return None
    kwargs = {"arm": arm, "gripper": args.get("gripper"), "tol": args.get("tol"),
              "step_clip": args.get("step_clip"), "max_steps": required}
    if args.get("target_angle") is not None:
        kwargs["target_pitch" if outcome.get("rot_kind") == "pitch" else "target_yaw"] = args["target_angle"]
    keyword_text = ", ".join(f"{key}={value!r}" for key, value in kwargs.items())
    return f"print(robo.move_to({outcome['target_xyz']!r}, {keyword_text}))"
