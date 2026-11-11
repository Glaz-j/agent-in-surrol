"""Host-side, policy-independent interventions and motion measurements."""
from __future__ import annotations

import copy
import time

import numpy as np

from repro.paired.scene import jsonable

VERSION = "efficiency-scenarios-v1"
TASKS = ("NeedlePick", "PegTransfer", "BiPegTransfer")
CONDITIONS = ("clean", "position", "attenuation")


def specification(condition):
    if condition not in CONDITIONS:
        raise ValueError("unknown condition")
    return {"version": VERSION, "condition": condition,
            "translation_m": [0.002, 0.0, 0.0] if condition == "position" else [0.0]*3,
            "attenuation": {"start_step": 6, "stop_step_exclusive": 12, "gain": 0.5}
            if condition == "attenuation" else None}


def transformed_action(action, step, spec):
    applied = np.asarray(action, dtype=np.float64).copy()
    attenuation = spec["attenuation"]
    if attenuation and attenuation["start_step"] <= step < attenuation["stop_step_exclusive"]:
        if applied.shape not in ((5,), (10,)):
            raise ValueError("PSM action shape required")
        for start in range(0, len(applied), 5):
            applied[start:start+3] *= attenuation["gain"]
    return applied


def apply_initial_geometry(backend, spec):
    """Move intact fixtures before step zero; never expose the intervention ID."""
    import pybullet as p
    if backend.env_steps() != 0:
        raise ValueError("initial geometry requires step zero")
    delta = np.asarray(spec["translation_m"]) * backend._scaling
    if not np.any(delta):
        return {"moved_bodies": [], "delta_world": delta.tolist()}
    inner = backend._inner
    if backend.task == "NeedlePick":
        bodies = [inner.obj_id]
    elif backend.task in ("PegTransfer", "BiPegTransfer"):
        bodies = [inner.obj_ids["fixed"][1], *inner.obj_ids["rigid"]]
    else:
        raise ValueError("unreviewed geometry intervention")
    bodies = sorted(set(int(body) for body in bodies))
    for body in bodies:
        position, orientation = p.getBasePositionAndOrientation(body)
        linear, angular = p.getBaseVelocity(body)
        p.resetBasePositionAndOrientation(body, np.asarray(position)+delta, orientation)
        p.resetBaseVelocity(body, linearVelocity=linear, angularVelocity=angular)
    inner.goal = np.asarray(inner.goal).copy() + delta
    # Recompute the official expert's waypoints for the new geometry for BOTH
    # arms. They are not exposed to the policy or used to score policy behavior.
    inner._sample_goal_callback()
    backend._obs = inner._get_obs()
    return {"moved_bodies": bodies, "delta_world": delta.tolist()}


class Recorder:
    """Wrap one backend instance; no global adapter/runtime changes."""
    def __init__(self, backend, spec):
        self.backend = backend
        self.spec = spec
        self.actions = []
        self.primitives = []
        self.path_world = [0.0] * backend._n_arms
        self.original_step = backend._step
        self.original_tool = backend.execute_tool
        backend._step = self.step
        backend.execute_tool = self.execute_tool

    def states(self):
        return jsonable([self.backend._state_payload(arm) for arm in range(self.backend._n_arms)])

    def step(self, action):
        backend = self.backend
        before_step = backend.env_steps()
        before = [np.asarray(backend._tip_pos(arm)) for arm in range(backend._n_arms)]
        applied = transformed_action(action, before_step, self.spec)
        self.original_step(applied)
        if backend.env_steps() == before_step:
            return
        after = [np.asarray(backend._tip_pos(arm)) for arm in range(backend._n_arms)]
        for arm in range(backend._n_arms):
            self.path_world[arm] += float(np.linalg.norm(after[arm]-before[arm]))
        self.actions.append(jsonable({"step": before_step, "requested": action,
                                      "applied": applied, "tip_before": before, "tip_after": after}))

    def execute_tool(self, name, arguments):
        before = self.states()
        started = time.perf_counter()
        event = {"name": name, "arguments": copy.deepcopy(arguments), "before": before}
        try:
            result = self.original_tool(name, arguments)
            event["returned"] = jsonable(result)
            return result
        except BaseException as exc:
            event["exception_type"] = type(exc).__name__
            raise
        finally:
            event["after"] = self.states()
            event["wall_s"] = time.perf_counter()-started
            self.primitives.append(event)

    def metrics(self):
        return {"path_world_per_arm": self.path_world,
                "path_m_per_arm": [value/self.backend._scaling for value in self.path_world],
                "path_m_total": sum(self.path_world)/self.backend._scaling,
                "action_count": len(self.actions), "primitive_count": len(self.primitives)}
