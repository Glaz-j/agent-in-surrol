"""Evidence and negative tests for the one registered post-boot-error amendment."""
import copy
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from repro.agent_evaluation.transport import encode
from repro.agent_evaluation_campaign import amendments as a
from repro.agent_evaluation_campaign.protocol import sources, validate

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/agent-evaluation-formal-v1-20261117"


class AmendmentTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((BASE / "protocol.json").read_bytes())

    def copy_fixture(self, root):
        for name in (a.NAME + ".json", *a.ARTIFACTS):
            target = root / "amendments" / name
            target.parent.mkdir(exist_ok=True)
            target.write_bytes((BASE / "amendments" / name).read_bytes())

    def test_current_runtime_is_closed_and_parent_protocol_unchanged(self):
        manifest = a.load(BASE, self.plan, actual_sources=sources(), required=True)
        self.assertEqual(validate(BASE / "protocol.json"), self.plan)
        self.assertEqual(manifest["effective_start_index"], 1506)
        self.assertEqual(sources()["agent_runtime"], self.plan["sources"]["agent_runtime"])
        self.assertEqual(a.sha((BASE / "protocol.json").read_bytes()),
                         "4aa99a0bd9352be77de7ee5d141d2a5fffc2ed942aca342789b2b94ee0c03ff1")

    def test_resealed_wrong_boundary_and_unregistered_native_change_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); self.copy_fixture(root)
            path = root / a.RELATIVE
            manifest = json.loads(path.read_bytes())
            manifest["effective_start_index"] -= 1
            manifest["sha256"] = a.sha(encode({k: v for k, v in manifest.items() if k != "sha256"}))
            path.write_bytes(encode(manifest))
            with self.assertRaisesRegex(ValueError, "boundary"):
                a.load(root, self.plan, required=True)
        current = copy.deepcopy(sources())
        name = next(iter(current["agent_runtime"]["evaluation_sources"]))
        current["agent_runtime"]["evaluation_sources"][name] = "0" * 64
        with self.assertRaisesRegex(ValueError, "unregistered implementation"):
            a.load(BASE, self.plan, actual_sources=current, required=True)

    def test_source_and_validation_artifacts_cannot_be_altered(self):
        for suffix in ("-sources.tar.gz", "-validation.json", "-validation-evidence.tar.gz"):
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); self.copy_fixture(root)
                path = root / "amendments" / (a.NAME + suffix)
                path.write_bytes(path.read_bytes() + b"changed")
                with self.assertRaisesRegex(ValueError, "artifact hash"):
                    a.load(root, self.plan, required=True)

    def test_legacy_attempt_is_not_relabelled_and_new_process_is_bound(self):
        manifest = a.load(BASE, self.plan, required=True)
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            a.verify_case(folder, self.plan, 1505, None, process={})
            path = folder / "source-amendment.json"
            path.write_bytes(encode(a.receipt(self.plan, 1506, manifest)))
            with self.assertRaisesRegex(ValueError, "legacy attempt"):
                a.verify_case(folder, self.plan, 1505, manifest, process={})
            a.verify_case(folder, self.plan, 1506, manifest,
                          process={"source_amendment_sha256": manifest["sha256"]})
            with self.assertRaisesRegex(ValueError, "process source"):
                a.verify_case(folder, self.plan, 1506, manifest, process={})
            with self.assertRaisesRegex(ValueError, "case receipt"):
                a.verify_case(folder, self.plan, 1507, manifest)

    def test_mirror_is_immutable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            a.mirror(BASE / "protocol.json", root, self.plan)
            a.mirror(BASE / "protocol.json", root, self.plan)
            target = root / a.RELATIVE
            target.write_bytes(b"altered")
            with self.assertRaisesRegex(ValueError, "mirror changed"):
                a.mirror(BASE / "protocol.json", root, self.plan)
            self.assertEqual(target.read_bytes(), b"altered")

    def test_all_forty_physical_fingerprints_can_be_rebuilt_from_sealed_evidence(self):
        manifest = a.load(BASE, self.plan, required=True)
        raw = (BASE / "amendments" / (a.NAME + "-validation-evidence.tar.gz")).read_bytes()
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
            files = {m.name: archive.extractfile(m).read() for m in archive.getmembers() if m.isfile()}
        summary = json.loads(files["validation/summary.json"])
        self.assertEqual(summary["checks"], 40)
        self.assertEqual(summary["model_requests"], 0)
        for row in summary["rows"]:
            prefix = f"validation/{row['task']}_s{row['seed']}_v{row['variant']}/"
            for name, key in (("scene", "initial_scene_sha256"), ("observation", "initial_observation_sha256"),
                              ("trajectory", "trajectory_sha256")):
                before = files[prefix + "before/state/" + name + ".json"]
                after = files[prefix + "after/state/" + name + ".json"]
                self.assertEqual(before, after)
                if row["fingerprint"][key] is not None:
                    self.assertEqual(a.sha(before.rstrip(b"\n")), row["fingerprint"][key])
            for frame in row["fingerprint"]["initial_images"]:
                card = json.loads(files[prefix + "before/card.json"])
                filename = Path(card["images"][frame["name"]]).name
                before = files[prefix + "before/card/" + filename]
                after = files[prefix + "after/card/" + filename]
                self.assertEqual(before, after)
                self.assertEqual(a.sha(before), frame["sha256"])
            self.assertTrue(row["zero_environment_steps"])
        self.assertEqual(manifest["artifacts"][a.NAME + "-validation.json"], a.sha(files["validation/summary.json"]))


if __name__ == "__main__":
    unittest.main()
