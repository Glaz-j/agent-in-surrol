"""Mutation checks: plausible aggregate scores must not hide invalid evidence."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.report_efficiency_suite import audit, digest


class AuditMutationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.case = {"id": "NeedlePick_s0_clean_expert", "task": "NeedlePick", "seed": 0,
                     "condition": "clean", "policy": "expert"}
        self.folder = self.root / self.case["id"]
        self.folder.mkdir()
        self.spec = {"condition": "clean", "translation_m": [0, 0, 0], "attenuation": None}
        self.identity = {"test_fixture": True}
        manifest = {"cases": [self.case], "bundle_sha256": "b"*64,
                    "implementation": self.identity, "scenarios": [self.spec]}
        manifest["sha256"] = digest(manifest)
        self.write(self.root / "manifest.json", manifest)
        self.write(self.folder / "process.json", {"exit_code": 0, "timed_out": False})
        self.write(self.folder / "implementation.json", self.identity)
        self.write(self.folder / "scenario.json", self.spec)
        self.write(self.folder / "actions.json", [{"step": 0, "requested": [1, 0, 0, 0, -1],
                   "applied": [1, 0, 0, 0, -1], "tip_before": [[0, 0, 0]], "tip_after": [[1, 0, 0]]}])
        self.write(self.folder / "final_state.json", [{"success": True, "world_scale": 5}])
        self.write(self.folder / "public_trace.json", [])
        self.result = {**self.case, "status": "completed", "error": None, "source_bundle_sha256": "b"*64,
                       "implementation_sha256": digest(self.identity), "scenario_sha256": digest(self.spec),
                       "env_steps": 1, "action_count": 1, "path_world_per_arm": [1.0], "path_m_total": .2,
                       "success": True, "model_calls": 0, "input_tokens": 0, "output_tokens": 0,
                       "initial_scene_sha256": "scene", "initial_observation_sha256": "obs",
                       "execution_s": .1, "total_wall_s": .2}
        self.refresh_result()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, value):
        path.write_text(json.dumps(value), encoding="utf-8")

    def refresh_result(self):
        self.result["evidence_sha256"] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in self.folder.glob("*.json") if path.name not in ("result.json", "process.json")}
        self.write(self.folder / "result.json", self.result)

    def test_valid_fixture(self):
        self.assertTrue(audit(self.root)["complete_valid"])

    def test_reject_tampered_trace(self):
        self.write(self.folder / "public_trace.json", [{"hidden": "change"}])
        self.assertFalse(audit(self.root)["complete_valid"])

    def test_reject_rehashed_wrong_motion(self):
        actions = json.loads((self.folder / "actions.json").read_text())
        actions[0]["applied"][0] = .5
        self.write(self.folder / "actions.json", actions)
        self.refresh_result()
        self.assertFalse(audit(self.root)["complete_valid"])

    def test_reject_invented_speedup(self):
        self.result["path_m_total"] = .1
        self.refresh_result()
        self.assertFalse(audit(self.root)["complete_valid"])

    def test_reject_missing_process(self):
        (self.folder / "process.json").unlink()
        self.assertFalse(audit(self.root)["complete_valid"])

    def test_reject_implementation_drift(self):
        self.result["implementation_sha256"] = "different"
        self.refresh_result()
        self.assertFalse(audit(self.root)["complete_valid"])


if __name__ == "__main__":
    unittest.main()
