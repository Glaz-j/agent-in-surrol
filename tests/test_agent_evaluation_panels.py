import copy
import unittest
import numpy as np
from repro.agent_evaluation_panels.attenuation import specification, transform
from repro.agent_evaluation_panels.language import ORIGINAL, REWRITES, apply_instruction
from repro.agent_evaluation_panels.calibrate import select
from repro.paired.suite import TASKS


class PanelTests(unittest.TestCase):
    def test_calibration_requires_all_tasks_and_actual_exposure(self):
        rows = [{"case": {"task": task, "seed": seed, "gain": gain},
                 "status": "completed", "success": True, "changed_command_steps": int(gain != 1.)}
                for task in TASKS for seed in (0, 1) for gain in (1., .75, .5)]
        self.assertEqual(select(rows)["selected_gain"], .5)
        for row in rows:
            if row["case"]["task"] == "NeedlePick" and row["case"]["gain"] == .5:
                row["success"] = False
        self.assertEqual(select(rows)["selected_gain"], .75)
        for row in rows:
            if row["case"]["task"] == "MisOrient":
                row["changed_command_steps"] = 0
        self.assertIsNone(select(rows)["selected_gain"])
        self.assertIsNone(select(rows[:-1])["selected_gain"])
        self.assertIsNone(select(rows + [rows[0]])["selected_gain"])

    def test_psm_jaws_and_yaw_are_not_attenuated(self):
        action = np.array([.2, .4, .6, .8, 1., -.2, -.4, -.6, -.8, -1.])
        applied = transform(action, 0, specification("BiPegTransfer", .5))
        np.testing.assert_allclose(applied, [.1, .2, .3, .8, 1., -.1, -.2, -.3, -.8, -1.])
        np.testing.assert_allclose(action, [.2, .4, .6, .8, 1., -.2, -.4, -.6, -.8, -1.])

    def test_ecm_channels_and_absolute_window_boundary(self):
        np.testing.assert_allclose(transform([.8], 11, specification("MisOrient", .5)), [.4])
        np.testing.assert_allclose(transform([.8], 12, specification("MisOrient", .5)), [.8])
        np.testing.assert_allclose(transform([.4, .8, -.4], 119, specification("ActiveTrack", .75)), [.3, .6, -.3])
        np.testing.assert_allclose(transform([.4, .8, -.4], 120, specification("ActiveTrack", .75)), [.4, .8, -.4])
        with self.assertRaises(ValueError):
            transform([0, 0, 0], 0, specification("MisOrient", .5))

    def test_instruction_changes_only_language_and_rejects_live_scene(self):
        class Backend:
            task = "NeedlePick"
            step = 0
            def env_steps(self):
                return self.step
        backend = Backend()
        backend._task_language = ORIGINAL[backend.task]
        backend._envelopes = [{"task_language": backend._task_language, "state": {"goal": [1, 2, 3], "step": 0}}]
        before = copy.deepcopy(backend._envelopes[0]["state"])
        evidence = apply_instruction(backend, 1)
        self.assertEqual(backend._task_language, REWRITES[backend.task][1])
        self.assertEqual(backend._envelopes[0]["state"], before)
        self.assertTrue(evidence["task_id_retained"])
        backend.step = 1
        with self.assertRaises(ValueError):
            apply_instruction(backend, 0)


if __name__ == "__main__":
    unittest.main()
