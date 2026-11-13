"""The supplemental inventory must not hide corrupt or unrelated artifacts."""
import json
from pathlib import Path
import tempfile
import unittest

from scripts.report_skill_group_factorial_closure import physical_json_closure
from repro.program_learning.artifacts import sha


class ClosureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.relative = 'calibration/original/case'
        self.dest = self.root/self.relative
        self.dest.mkdir(parents=True)
        self.job = self.dest.parent/'case-job.json'
        self.job.write_text('{}')
        (self.dest/'process.json').write_text('{}')
        (self.dest/'actions.json').write_text('[]')
        self.result = {'evidence_sha256': {'actions.json': sha(self.dest/'actions.json')}}
        self.seal()

    def seal(self):
        (self.dest/'result.json').write_text(json.dumps(self.result))
        (self.dest/'receipt.json').write_text(json.dumps({
            'job_sha256': sha(self.job), 'process_sha256': sha(self.dest/'process.json'),
            'result_sha256': sha(self.dest/'result.json')}))

    def test_unrelated_json_is_not_admitted(self):
        rogue = self.dest/'unaccounted.json'
        rogue.write_text('{}')
        allowed = physical_json_closure(self.root, self.relative, self.job)
        self.assertEqual(set(self.root.rglob('*.json'))-allowed, {rogue})

    def test_corrupt_authenticated_evidence_is_rejected(self):
        (self.dest/'actions.json').write_text('[1]')
        with self.assertRaisesRegex(ValueError, 'evidence hash mismatch'):
            physical_json_closure(self.root, self.relative, self.job)

    def test_foreign_evidence_is_rejected_even_with_correct_hash(self):
        outside = self.dest.parent/'foreign.json'
        outside.write_text('{}')
        self.result['evidence_sha256']['../foreign.json'] = sha(outside)
        self.seal()
        with self.assertRaisesRegex(ValueError, 'escapes episode'):
            physical_json_closure(self.root, self.relative, self.job)

    def test_changed_receipt_link_is_rejected(self):
        self.job.write_text('{"changed": true}')
        with self.assertRaisesRegex(ValueError, 'job/process receipt mismatch'):
            physical_json_closure(self.root, self.relative, self.job)


if __name__ == '__main__':
    unittest.main()
