"""Reject altered selection, ordered responses, provenance and source costs."""
import copy
from pathlib import Path
import unittest

from repro.cohort.bundle import verify, read, digest

ROOT = Path(__file__).resolve().parents[1]


class SourceCohortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = read(ROOT / "results/efficiency-recovery-20261112/sources/native-seed1.json")

    def altered(self, edit, pattern):
        bundle = copy.deepcopy(self.bundle)
        edit(bundle)
        bundle["bundle_sha256"] = digest({k:v for k,v in bundle.items() if k != "bundle_sha256"})
        with self.assertRaisesRegex(ValueError, pattern):
            verify(bundle)

    def test_complete_source_is_bound_to_audited_transcripts(self):
        verify(self.bundle)

    def test_no_task_can_be_dropped_after_seeing_outcomes(self):
        self.altered(lambda b:b["policies"].pop("BiPegTransfer"), "all ten source")

    def test_rehashed_response_edit_is_rejected(self):
        def edit(b):
            policy = b["policies"]["NeedlePick"]
            policy["responses"][0]["content"] = "altered control program"
            policy["response_sequence_sha256"] = digest(policy["responses"])
        self.altered(edit, "ordered assistant sequence")

    def test_rehashed_transcript_edit_is_rejected(self):
        def edit(b):
            policy = b["policies"]["NeedlePick"]
            policy["source_messages_json"] += " "
        self.altered(edit, "transcript bytes")

    def test_source_seed_cannot_be_relabelled(self):
        self.altered(lambda b:b.update(source_seed=2), "source task/seed")

    def test_source_generation_cost_cannot_be_zeroed(self):
        def edit(b):
            b["policies"]["NeedlePick"]["source_development_cost"]["tokens"]["total_tokens"] = 0
        self.altered(edit, "source cost")


if __name__ == "__main__":
    unittest.main()
