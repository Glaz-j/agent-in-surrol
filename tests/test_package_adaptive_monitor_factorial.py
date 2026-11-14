"""Portable evidence restoration must preserve bytes and reject foreign paths."""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import seal
from scripts import package_adaptive_monitor_factorial as package


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.addCleanup(patch.stopall)
        patch.object(package, 'ROOT', self.root).start()

    def bundle(self, name, *, link=False):
        archive = self.root/'results/evidence.tar.gz'
        archive.parent.mkdir(exist_ok=True)
        data = b'{"native_evidence": true}\n'
        with tarfile.open(archive, 'w:gz') as handle:
            member = tarfile.TarInfo(name)
            if link:
                member.type = tarfile.SYMTYPE
                member.linkname = '/tmp/foreign'
                handle.addfile(member)
            else:
                member.size = len(data)
                handle.addfile(member, io.BytesIO(data))
        manifest = seal({'schema': 'portable-native-evidence-v1', 'archive': 'results/evidence.tar.gz',
                         'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                         'files': {name: {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}}})
        path = archive.with_suffix('.json')
        path.write_text(json.dumps(manifest), encoding='utf-8')
        return path, data

    def test_restore_exact_and_idempotent_but_reject_differing_file(self):
        name = 'runs/adaptive-monitor-factorial-test/development/A/aux/evidence.json'
        manifest, data = self.bundle(name)
        self.assertEqual(package.restore(manifest)['restored_files'], 1)
        self.assertEqual((self.root/name).read_bytes(), data)
        self.assertEqual(package.restore(manifest)['restored_files'], 0)
        (self.root/name).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'existing native evidence differs'):
            package.restore(manifest)
        self.assertEqual((self.root/name).read_bytes(), b'changed')

    def test_foreign_study_rejected(self):
        name = 'runs/another-study/aux/evidence.json'
        manifest, _ = self.bundle(name)
        with self.assertRaisesRegex(ValueError, 'outside intended study'):
            package.restore(manifest)
        self.assertFalse((self.root/name).exists())

    def test_path_traversal_rejected(self):
        manifest, _ = self.bundle('../outside.json')
        with self.assertRaisesRegex(ValueError, 'unexpected archive member'):
            package.restore(manifest)

    def test_symbolic_link_rejected(self):
        manifest, _ = self.bundle('runs/adaptive-monitor-factorial-test/aux/link', link=True)
        with self.assertRaisesRegex(ValueError, 'unexpected archive member'):
            package.restore(manifest)


if __name__ == '__main__': unittest.main()
