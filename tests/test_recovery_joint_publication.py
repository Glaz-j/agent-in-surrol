import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

from repro.recovery_joint.publication import verify_published_files, verify_external_dependencies


class PublicationTests(unittest.TestCase):
    def test_installed_dependencies_require_exact_hashes_and_cannot_hide_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rel = 'resources/external/PyRUA-Lean-main/src/example.py'
            p = root/rel
            p.parent.mkdir(parents=True)
            p.write_bytes(b'fixture\r\n')
            expected = hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(verify_external_dependencies(root, {rel: expected})['files_verified'], 1)
            p.write_bytes(b'fixture\n')
            with self.assertRaisesRegex(ValueError, 'differs'):
                verify_external_dependencies(root, {rel: expected})
            for invalid in ('runs/study/output.json', 'repro/controller.py',
                            'resources/external/PyRUA-Lean-main/../../output.json'):
                with self.assertRaisesRegex(ValueError, 'invalid external'):
                    verify_external_dependencies(root, {invalid: expected})
            p.unlink()
            with self.assertRaises(FileNotFoundError):
                verify_external_dependencies(root, {rel: expected})

    def test_only_explicit_source_line_endings_can_differ_from_git(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def git(*args):
                return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)
            git('init', '--quiet')
            p = root/'controller.py'
            p.write_bytes(b'x = 1\n')
            git('-c', 'core.autocrlf=false', 'add', 'controller.py')
            git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                '-c', 'commit.gpgsign=false', 'commit', '--quiet', '-m', 'synthetic source')
            p.write_bytes(b'x = 1\r\n')
            expected = hashlib.sha256(p.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, 'differs'):
                verify_published_files(root, {'controller.py': expected}, ref='HEAD')
            proof = verify_published_files(root, {'controller.py': expected}, ref='HEAD',
                                           normalized_text_paths=('controller.py',))
            self.assertEqual(set(proof['source_line_ending_variants']), {'controller.py'})
            p.write_bytes(b'x = 2\r\n')
            with self.assertRaisesRegex(ValueError, 'differs'):
                verify_published_files(root, {'controller.py': hashlib.sha256(p.read_bytes()).hexdigest()},
                                       ref='HEAD', normalized_text_paths=('controller.py',))
            with self.assertRaisesRegex(ValueError, 'explicitly declared'):
                verify_published_files(root, {'raw.json': 'a'*64}, ref='HEAD', normalized_text_paths=('raw.json',))

    def test_exact_blob_binding_rejects_changed_or_unpublished_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def git(*args):
                return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)
            git('init', '--quiet')
            p = root/'study/evidence.json'
            p.parent.mkdir()
            p.write_bytes(b'{"valid": true}\n')
            (root/'audit.json').write_bytes(b'{}')
            git('-c', 'core.autocrlf=false', 'add', 'study/evidence.json', 'audit.json')
            git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                '-c', 'commit.gpgsign=false', 'commit', '--quiet', '-m', 'synthetic fixture')
            expected = hashlib.sha256(p.read_bytes()).hexdigest()
            proof = verify_published_files(root, {'study/evidence.json': expected}, ref='HEAD', complete_directories=('study',))
            self.assertEqual(proof['files_verified'], 1)
            p.write_bytes(b'{"valid": false}\n')
            with self.assertRaisesRegex(ValueError, 'differs'):
                verify_published_files(root, {'study/evidence.json': expected}, ref='HEAD')
            with self.assertRaisesRegex(ValueError, 'differs'):
                verify_published_files(root, {'study/evidence.json': hashlib.sha256(p.read_bytes()).hexdigest()}, ref='HEAD')
            (root/'extra.json').write_bytes(b'new attempt')
            with self.assertRaisesRegex(ValueError, 'absent'):
                verify_published_files(root, {'extra.json': hashlib.sha256(b'new attempt').hexdigest()}, ref='HEAD')

            with self.assertRaisesRegex(ValueError, 'invalid publication'):
                verify_published_files(root, {'../outside': 'a'*64}, ref='HEAD')
            with self.assertRaisesRegex(ValueError, 'nonempty'):
                verify_published_files(root, {}, ref='HEAD')
            p.unlink()
            with self.assertRaisesRegex(ValueError, 'coverage differs'):
                verify_published_files(root, {'audit.json': hashlib.sha256(b'{}').hexdigest()},
                                       ref='HEAD', complete_directories=('study',))


if __name__ == '__main__':
    unittest.main()
