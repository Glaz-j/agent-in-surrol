from pathlib import Path
import tarfile
import tempfile
import unittest

from scripts.audit_agent_evaluation_campaign import audit_episode, read, sha
from repro.agent_evaluation.study import receipt_accounting
from repro.agent_evaluation.transport import encode

ROOT = Path(__file__).resolve().parents[1]


class FormalAuditTests(unittest.TestCase):
    def fixture(self, root):
        archive_path = ROOT / "results/agent-evaluation-development-v1-20261117/evidence.tar.gz"
        with tarfile.open(archive_path) as archive:
            for member in archive.getmembers():
                target = root / member.name
                target.resolve().relative_to(root.resolve())
                if member.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.extractfile(member).read())
        run = root / "runs/agent-evaluation-development-v1-20261117"
        case = next(c for c in read(run / "protocol.json")["cases"] if c["method"] == "direct")
        folder = run / case["id"]
        return case, folder

    def listed(self, folder):
        result = folder / "episode/result.json"
        return {"process": read(folder / "process.json"), "result_sha256": sha(result) if result.exists() else None,
                "accounting": receipt_accounting(folder / "episode")}

    def reseal(self, episode):
        result = read(episode / "result.json")
        result["evidence_sha256"] = {p.relative_to(episode).as_posix(): sha(p)
            for p in episode.rglob("*") if p.is_file() and p.name != "result.json"}
        (episode / "result.json").write_bytes(encode(result))

    def test_public_evidence_reconstructs_native_state_and_all_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            case, folder = self.fixture(Path(tmp))
            row = audit_episode(case, folder, self.listed(folder))
            self.assertTrue(row["native_success"])
            self.assertEqual(row["requests"], 3)
            self.assertIsNotNone(row["physical_initial_identity"])
            self.assertEqual(row["usage"], row["meter_usage"])

    def test_resealed_provider_usage_edit_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            case, folder = self.fixture(Path(tmp))
            episode = folder / "episode"
            request = sorted((episode / "requests").glob("request_*"))[0]
            response = read(request / "response.body")
            response["usage"]["prompt_tokens"] += 1
            response["usage"]["total_tokens"] += 1
            (request / "response.body").write_bytes(encode(response))
            record = read(request / "record.json")
            record["response_sha256"] = sha(request / "response.body")
            (request / "record.json").write_bytes(encode(record))
            self.reseal(episode)
            with self.assertRaisesRegex(ValueError, "raw provider usage"):
                audit_episode(case, folder, self.listed(folder))

    def test_partial_attempt_recovers_available_usage_and_retains_unknown_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            case, folder = self.fixture(Path(tmp))
            episode = folder / "episode"
            original = read(episode / "result.json")["accounting"]["usage"]["total_tokens"]["known_sum"]
            request = sorted((episode / "requests").glob("request_*"))[-1]
            (request / "record.json").unlink()
            (episode / "result.json").unlink()
            (episode / "final_state.json").unlink()
            process = read(folder / "process.json")
            process.update(exit_code=-15, timed_out=True)
            (folder / "process.json").write_bytes(encode(process))
            row = audit_episode(case, folder, self.listed(folder))
            self.assertTrue(row["infrastructure_failure"])
            self.assertIsNone(row["native_success"])
            self.assertEqual(row["recovered_usage_receipts"], 1)
            self.assertEqual(row["usage"]["total_tokens"]["known_sum"], original)
            self.assertEqual(row["meter_usage"]["total_tokens"]["unknown_records"], 1)
            response = read(request / "response.body")
            response["usage"]["total_tokens"] = -1
            (request / "response.body").write_bytes(encode(response))
            invalid = audit_episode(case, folder, self.listed(folder))
            self.assertEqual(invalid["invalid_usage_receipts"], 1)
            self.assertEqual(invalid["usage"]["total_tokens"]["unknown_records"], 1)
            (request / "response.body").unlink()
            missing = audit_episode(case, folder, self.listed(folder))
            self.assertEqual(missing["usage"]["total_tokens"]["unknown_records"], 1)
            self.assertEqual(missing["recovered_usage_receipts"], 0)

    def test_resealed_initial_diagnostic_edit_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            case, folder = self.fixture(Path(tmp))
            episode = folder / "episode"
            scene_path = episode / "host_diagnostics/scene.json"
            scene = read(scene_path)
            scene["seed"] += 1
            scene_path.write_bytes(encode(scene))
            self.reseal(episode)
            with self.assertRaisesRegex(ValueError, "initial diagnostic"):
                audit_episode(case, folder, self.listed(folder))


if __name__ == "__main__":
    unittest.main()
