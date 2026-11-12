import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from scripts import package_monitor_factorial as module
from repro.program_learning.artifacts import read,write_new,sha,seal


class ArchiveTests(unittest.TestCase):
    def test_reserved_windows_components(self):
        for name in ('run/aux/file.json','run/aux.json','run/CON','run/com1.txt'):
            self.assertTrue(module.reserved(name))
        self.assertFalse(module.reserved('run/auxiliary/check.json'))

    def test_roundtrip_preserves_evidence_and_removes_only_reserved_index_entries(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'ROOT',Path(d)):
            root=Path(d)
            def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL)
            git('init','-q');git('-c','user.name=Archive Test','-c','user.email=archive@example.invalid','commit','-q','--allow-empty','-m','fixture')
            source=root/'runs/monitor-factorial-fixture/aux/payload.bin';source.parent.mkdir(parents=True)
            original=b'\x00\xffnative\r\nbytes';source.write_bytes(original)
            safe=root/'runs/monitor-factorial-fixture/safe.json';safe.write_text('{}')
            git('add','runs')
            result=module.package(root/'results/native.tar.gz')
            staged=git('diff','--cached','--name-only').decode()
            self.assertNotIn('/aux/',staged);self.assertIn('safe.json',staged)
            self.assertEqual(module.restore(root/result['manifest'])['restored_files'],0)
            source.unlink()
            self.assertEqual(module.restore(root/result['manifest'])['restored_files'],1)
            self.assertEqual(source.read_bytes(),original)
            source.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'existing native evidence differs'):module.restore(root/result['manifest'])
            self.assertEqual(source.read_bytes(),b'changed')

    def test_restore_rejects_traversal_even_with_matching_archive_hash(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'ROOT',Path(d)):
            root=Path(d);archive=root/'escape.tar.gz'
            with tarfile.open(archive,'w:gz') as bundle:
                info=tarfile.TarInfo('../outside');info.size=1;bundle.addfile(info,io.BytesIO(b'x'))
            manifest=seal({'archive':'escape.tar.gz','archive_sha256':sha(archive),'files':{'../outside':{'bytes':1,'sha256':'unused'}}})
            mp=root/'manifest.json';write_new(mp,manifest)
            with self.assertRaisesRegex(ValueError,'unexpected archive member'):module.restore(mp)


if __name__=='__main__':unittest.main()
