"""Check the auditor against the small published development evidence fixture."""
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from scripts import audit_agent_evaluation_development as auditor

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "results/agent-evaluation-development-v1-20261117"


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        with tarfile.open(PUBLIC / "evidence.tar.gz", "r:gz") as archive:
            for member in archive:
                self.assertTrue(member.isfile())
                path = (self.root / member.name).resolve()
                path.relative_to(self.root)
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as stream:
                    path.write_bytes(stream.read())
        self.run_path = self.root / "runs/agent-evaluation-development-v1-20261117"

    def audit(self):
        return auditor.audit(PUBLIC / "protocol.json", self.run_path)

    def test_public_archive_reconstructs_all_attempts(self):
        result = self.audit()
        self.assertEqual(result["completed_episodes"], 5)
        self.assertEqual(result["requests"], 13)
        self.assertTrue(result["initial_state_information_runtime_parity"])

    def test_modified_provider_usage_is_rejected(self):
        response = next(self.run_path.glob("*/episode/requests/request_001/response.body"))
        payload = json.loads(response.read_bytes())
        payload["usage"]["completion_tokens"] += 1
        payload["usage"]["total_tokens"] += 1
        response.write_bytes(auditor.encode(payload))
        with self.assertRaisesRegex(ValueError, "episode evidence changed"):
            self.audit()

    def test_missing_attempt_cannot_publish_complete_summary(self):
        summary_path = self.run_path / "summary.json"
        summary = json.loads(summary_path.read_bytes())
        summary["rows"].pop()
        summary["attempted"] -= 1
        summary_path.write_bytes(auditor.encode(summary))
        with self.assertRaisesRegex(ValueError, "slice incomplete"):
            self.audit()


if __name__ == "__main__":
    unittest.main()
