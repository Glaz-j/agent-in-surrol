"""Task-aware execution-gain intervention at the backend's simulator-step boundary."""
import numpy as np
from repro.paired.scene import jsonable
from repro.deployment.measurement import Recorder as CleanRecorder
from repro.stress.scenarios import specification as clean_specification
from repro.paired.suite import TASKS


def specification(task, gain):
    if task not in TASKS or gain not in (1.0, 0.75, 0.5):
        raise ValueError("unregistered calibration condition")
    horizon = 500 if task == "ActiveTrack" else 50
    if task in ("NeedleRegrasp", "BiPegTransfer"):
        dimensions, channels = 10, [0, 1, 2, 5, 6, 7]
    elif task in TASKS[:6]:
        dimensions, channels = 5, [0, 1, 2]
    elif task == "MisOrient":
        dimensions, channels = 1, [0]
    else:
        dimensions, channels = 3, [0, 1, 2]
    return {"schema": "evaluation-action-attenuation-v1", "task": task, "gain": gain,
            "start_step": 0, "stop_step_exclusive": 120 if horizon == 500 else 12,
            "horizon": horizon, "window_fraction": 0.24, "dimensions": dimensions,
            "channels": channels, "trigger": "zero-based environment step, independent of policy calls"}


def transform(action, step, spec):
    applied = np.asarray(action, dtype=np.float64).copy()
    if applied.shape != (spec["dimensions"],) or not np.isfinite(applied).all():
        raise ValueError("action does not match task channels")
    if type(step) is not int or step < 0:
        raise ValueError("invalid simulator step")
    active = spec["start_step"] <= step < spec["stop_step_exclusive"]
    if active:
        applied[spec["channels"]] *= spec["gain"]
    return applied


class Recorder(CleanRecorder):
    """Share observation/primitive recording; override only the physical step map."""
    def __init__(self, backend, gain):
        self.intervention = specification(backend.task, gain)
        super().__init__(backend, clean_specification("clean"))

    def step(self, action):
        backend, spec = self.backend, self.intervention
        step = backend.env_steps()
        before = ([np.asarray(backend._eef_pos())] if self.ecm else
                  [np.asarray(backend._tip_pos(arm)) for arm in range(backend._n_arms)])
        applied = transform(action, step, spec)
        self.original_step(applied)
        if backend.env_steps() == step:
            return
        after = ([np.asarray(backend._eef_pos())] if self.ecm else
                 [np.asarray(backend._tip_pos(arm)) for arm in range(backend._n_arms)])
        for arm, (a, b) in enumerate(zip(before, after)):
            self.path_world[arm] += float(np.linalg.norm(b - a))
        active = spec["start_step"] <= step < spec["stop_step_exclusive"] and spec["gain"] != 1.0
        changed = bool(np.any(applied != np.asarray(action)))
        self.actions.append(jsonable({"step": step, "requested": action, "applied": applied,
            "tip_before": before, "tip_after": after, "window_active": active, "command_changed": changed}))

    def metrics(self):
        return {**super().metrics(), "intervention": self.intervention,
                "window_exposed_steps": sum(a["window_active"] for a in self.actions),
                "changed_command_steps": sum(a["command_changed"] for a in self.actions)}
