from collections import defaultdict
import copy
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.aggregate_agent_evaluation_campaign import aggregate, register_pairing
from scripts.audit_agent_evaluation_campaign import read, sha
from repro.agent_evaluation.transport import encode

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "results/agent-evaluation-formal-v1-20261117"


class AggregateTests(unittest.TestCase):
    def test_initial_release_cannot_claim_full_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            release = Path(tmp)
            shutil.copytree(PUBLIC / "batches/batch_000_B0", release / "batches/batch_000_B0")
            report = aggregate(PUBLIC / "protocol.json", release)
            self.assertEqual(report["audited_episodes"], 30)
            self.assertFalse(report["full_matrix_audited"])
            self.assertEqual(report["unattempted_or_unpublished_episodes"], 2670)
            self.assertEqual(report["verified_scene_ids"], 2)
            self.assertEqual(report["client_requests"], 68)

    def test_duplicate_case_is_rejected_even_after_audit_digest_is_updated(self):
        with tempfile.TemporaryDirectory() as tmp:
            release = Path(tmp)
            folder = release / "batches/batch_000_B0"
            shutil.copytree(PUBLIC / "batches/batch_000_B0", folder)
            report = read(folder / "audit.json")
            report["rows"][-1] = copy.deepcopy(report["rows"][0])
            (folder / "audit.json").write_bytes(encode(report))
            metadata = read(folder / "archive.json")
            metadata["audit_sha256"] = sha(folder / "audit.json")
            (folder / "archive.json").write_bytes(encode(metadata))
            with self.assertRaisesRegex(ValueError, "case order"):
                aggregate(PUBLIC / "protocol.json", release)

    def test_cross_panel_context_change_is_rejected(self):
        row = read(PUBLIC / "batches/batch_000_B0/audit.json")["rows"][0]
        parity, physical, groups = {}, {}, defaultdict(set)
        register_pairing(row, parity, physical, groups)
        changed = copy.deepcopy(row)
        changed["case"]["panel"] = "B1"
        changed["pairing"]["normalized_common_context_sha256"] = "extra-information"
        with self.assertRaisesRegex(ValueError, "cross-batch"):
            register_pairing(changed, parity, physical, groups)


if __name__ == "__main__":
    unittest.main()
