"""Ensure a published manual review cannot silently omit or miscite failures."""
import io
import json
import tarfile
import unittest

from scripts.publish_agent_evaluation_cause_review import digest, validate_reviews


class CauseReviewTests(unittest.TestCase):
    def fixture(self):
        batch, case = "batch_test", "failed_case"
        prefix = batch + "/" + case + "/episode/"
        evidence = {"final_state.json": b'[{"steps_left": 27}]',
                    "public_trace.json": b'[{"holding": false}]',
                    "workspace/cell_001.py": b'if not holding:\n    return\n'}
        result = {"evidence_sha256": {n: digest(raw) for n, raw in evidence.items()}}
        evidence["result.json"] = json.dumps(result).encode()
        result_hash = digest(evidence["result.json"])
        row = {"case": {"id": case}, "native_success": False,
               "result_sha256": result_hash, "env_steps": 23}
        audit = {"attempted_in_full": True, "attempted": 1, "planned": 1,
                 "batch_id": batch, "rows": [row]}
        review = {"case_id": case, "native_success": False, "result_sha256": result_hash,
                  "environment_steps": 23, "remaining_steps": 27,
                  "cause_labels": ["unsuccessful_physical_execution"],
                  "observations": ["No grasp at return."],
                  "sources": {n: {"member": prefix + n, "sha256": digest(raw)}
                              for n, raw in evidence.items()},
                  "evidence_locators": [
                      {"member": "public_trace.json", "json_pointer": "/0/holding", "supports": "No grasp"},
                      {"member": "workspace/cell_001.py", "line_start": 1, "line_end": 2, "supports": "Return branch"}]}
        document = {"batch_id": batch, "reviews": [review]}
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w") as writer:
            for name, raw in evidence.items():
                info = tarfile.TarInfo(prefix + name)
                info.size = len(raw)
                writer.addfile(info, io.BytesIO(raw))
        buffer.seek(0)
        archive = tarfile.open(fileobj=buffer)
        self.addCleanup(archive.close)
        return document, audit, archive

    def test_valid_failed_case_and_source_locators(self):
        self.assertEqual(validate_reviews(*self.fixture()), 1)

    def test_missing_or_duplicate_failure_is_rejected(self):
        for duplicate in (False, True):
            document, audit, archive = self.fixture()
            document["reviews"] = document["reviews"] * 2 if duplicate else []
            with self.assertRaisesRegex(ValueError, "coverage"):
                validate_reviews(document, audit, archive)

    def test_incomplete_batch_cannot_be_promoted(self):
        document, audit, archive = self.fixture()
        audit["attempted_in_full"] = False
        with self.assertRaisesRegex(ValueError, "incomplete"):
            validate_reviews(document, audit, archive)

    def test_relabelled_verdict_or_forged_source_is_rejected(self):
        for field in ("verdict", "source"):
            document, audit, archive = self.fixture()
            review = document["reviews"][0]
            if field == "verdict":
                review["native_success"] = True
            else:
                review["sources"]["public_trace.json"]["sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                validate_reviews(document, audit, archive)

    def test_nonexistent_pointer_and_out_of_range_line_are_rejected(self):
        for replacement in ({"json_pointer": "/9/holding"}, {"line_end": 9}):
            document, audit, archive = self.fixture()
            locator = document["reviews"][0]["evidence_locators"][0 if "json_pointer" in replacement else 1]
            locator.update(replacement)
            with self.assertRaises((ValueError, IndexError)):
                validate_reviews(document, audit, archive)


if __name__ == "__main__":
    unittest.main()
