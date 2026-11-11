"""Instrument six PSM and four ECM tasks without changing their public API."""
import numpy as np

from repro.efficiency.scenarios import Recorder as PsmRecorder, transformed_action
from repro.paired.scene import jsonable
from .program import ECM_TASKS


class Recorder(PsmRecorder):
    def __init__(self, backend, spec):
        self.ecm = backend.task in ECM_TASKS
        if not self.ecm:
            super().__init__(backend, spec)
            return
        if spec["attenuation"] or any(spec["translation_m"]):
            raise ValueError("ECM physical perturbations are not part of this protocol")
        self.backend, self.spec = backend, spec
        self.actions, self.primitives, self.path_world = [], [], [0.0]
        self.original_step, self.original_tool = backend._step, backend.execute_tool
        backend._step, backend.execute_tool = self.step, self.execute_tool

    def states(self):
        if self.ecm:
            return jsonable([self.backend._state_payload()])
        return super().states()

    def step(self, action):
        if not self.ecm:
            return super().step(action)
        backend = self.backend
        step = backend.env_steps()
        before = [np.asarray(backend._eef_pos())]
        applied = transformed_action(action, step, self.spec)
        self.original_step(applied)
        if backend.env_steps() == step:
            return
        after = [np.asarray(backend._eef_pos())]
        self.path_world[0] += float(np.linalg.norm(after[0]-before[0]))
        self.actions.append(jsonable({"step":step, "requested":action, "applied":applied,
                                      "tip_before":before, "tip_after":after}))
