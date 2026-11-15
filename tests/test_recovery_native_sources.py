import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repro.program_learning import artifacts
from repro.recovery_native_sources import bundle,registry


class SourceProvenance(unittest.TestCase):
    def fixture(self):
        value={'schema':bundle.SCHEMA,'source_id':100,'source_run':'runs/test-only',
               'source_audit':'results/test-only.json','generation_seed':4100,
               'policies':{'NeedlePick':{'responses':[]}}}
        return {**value,'bundle_sha256':artifacts.digest(value)}

    def test_response_tampering_cannot_be_hidden_by_resealing(self):
        original=self.fixture();changed=copy.deepcopy(original)
        changed['policies']['NeedlePick']['responses']=[{'role':'assistant','content':'changed'}]
        with self.assertRaisesRegex(ValueError,'identity mismatch'):bundle.verify(changed)
        changed['bundle_sha256']=artifacts.digest({k:v for k,v in changed.items() if k!='bundle_sha256'})
        with patch.object(bundle,'extract',return_value=original):
            with self.assertRaisesRegex(ValueError,'lineage or response sequence'):bundle.verify(changed)

    def test_registration_restores_legacy_sources_and_dispatch(self):
        original_sources=dict(artifacts.SOURCES);original_dispatch=registry.native_program.verify_source
        value=self.fixture()
        with tempfile.TemporaryDirectory(dir=artifacts.ROOT/'_internal') as temporary:
            path=Path(temporary)/'fixture.json';path.write_text(json.dumps(value),encoding='utf-8')
            relative=path.relative_to(artifacts.ROOT).as_posix()
            with patch.object(registry,'verify',return_value=value) as fresh, \
                 patch.object(registry.native_program,'verify_source',return_value='legacy') as legacy:
                with registry.registered({100:relative}):
                    self.assertEqual(artifacts.SOURCES[100],relative)
                    self.assertEqual(registry.native_program.verify_source(value),value)
                    fresh.assert_called_once_with(value)
                    self.assertEqual(registry.native_program.verify_source({'schema':'old'}),'legacy')
                    legacy.assert_called_once_with({'schema':'old'})
                    foreign={**value,'source_id':101}
                    with self.assertRaisesRegex(ValueError,'unregistered'):registry.native_program.verify_source(foreign)
                self.assertEqual(artifacts.SOURCES,original_sources)
            self.assertIs(registry.native_program.verify_source,original_dispatch)
            with self.assertRaisesRegex(ValueError,'disjoint'):
                with registry.registered({0:relative}):pass
        self.assertEqual(artifacts.SOURCES,original_sources)

    def test_evidence_paths_cannot_escape_repository(self):
        for path in ('../outside.json',str(artifacts.ROOT/'absolute.json')):
            with self.subTest(path=path),self.assertRaises(ValueError):bundle.repository_path(path)


if __name__=='__main__':unittest.main()
