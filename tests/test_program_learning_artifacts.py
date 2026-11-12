import copy
import tempfile
import unittest
from pathlib import Path

from repro.program_learning.artifacts import (
    ROOT, digest, original_program, validate_program, verify_seal, seal,
    repository_path, write_new, read,
)


class ArtifactTests(unittest.TestCase):
    def test_exact_original_sequence_and_full_native_horizon(self):
        for source in (0,1,2):
            for task in ('NeedlePick','BiPegTransfer','MisOrient','ActiveTrack'):
                p=original_program(source,task)
                _,native=validate_program(p)
                self.assertEqual(p['responses'],native['responses'])
                self.assertEqual(p['max_episode_steps'],500 if task=='ActiveTrack' else 50)

    def test_resealing_does_not_legalize_changed_original(self):
        p=original_program(0,'NeedlePick');p.pop('sha256')
        p['responses']=p['responses'][:-1]
        with self.assertRaisesRegex(ValueError,'original sequence'):
            validate_program(seal(p))

    def test_horizon_and_bundle_identity_are_enforced(self):
        for field,value in [('max_episode_steps',1000),('source',1)]:
            p=original_program(0,'NeedlePick');p.pop('sha256');p[field]=value
            with self.assertRaises(ValueError):validate_program(seal(p))

    def test_changed_payload_and_nonfinite_values_rejected(self):
        x=seal({'a':1});x['a']=2
        with self.assertRaises(ValueError):verify_seal(x)
        with self.assertRaises(ValueError):digest({'a':float('nan')})

    def test_paths_cannot_escape_repository(self):
        with self.assertRaises(ValueError):repository_path('../outside.json')
        with self.assertRaises(ValueError):repository_path(str(ROOT/'absolute.json'))

    def test_evidence_output_is_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'attempt.json';write_new(p,{'failure':True})
            with self.assertRaises(FileExistsError):write_new(p,{'failure':False})
            self.assertTrue(read(p)['failure'])


if __name__=='__main__':unittest.main()
