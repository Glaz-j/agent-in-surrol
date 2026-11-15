"""Bind already audited evidence to an immutable published Git snapshot.

This checks file identity, not robot outcomes. Its caller must require a full
study audit and verify its manifest/terminal/source bindings before exporting.
"""
import hashlib
from pathlib import Path
import re
import subprocess


EXTERNAL_ROOTS = ('resources/external/PyRUA-Lean-main/', 'resources/official_code/SurRoL/')


def verify_external_dependencies(root, files):
    """Check installed dependency bytes against hashes in a published manifest.

    Caller must independently publish/verify that manifest. This receipt does
    not claim that third-party dependency bytes are hosted in this repository.
    No experiment outputs or repository-owned code can take this path.
    """
    root = Path(root).resolve()
    for rel, expected in files.items():
        p = Path(rel)
        if (not rel.startswith(EXTERNAL_ROOTS) or p.is_absolute() or '..' in p.parts
                or '\\' in rel or '\n' in rel or '\r' in rel
                or not (root/p).resolve().is_relative_to(root)
                or not re.fullmatch('[0-9a-f]{64}', expected)):
            raise ValueError('invalid external dependency binding')
        if hashlib.sha256((root/p).read_bytes()).hexdigest() != expected:
            raise ValueError('installed dependency differs from frozen manifest: '+rel)
    return {'files_verified': len(files), 'sha256': dict(sorted(files.items())),
            'scope': 'Installed third-party bytes match the dependency hashes in the published pilot manifest; '
                     'these dependency bytes are not claimed to be hosted by this repository.'}


def verify_published_files(root, files, *, ref='origin/main', complete_directories=(), normalized_text_paths=()):
    root = Path(root).resolve()
    commit = subprocess.check_output(['git', 'rev-parse', '--verify', ref+'^{commit}'], cwd=root).decode().strip()
    if not re.fullmatch('[0-9a-f]{40}', commit) or not files:
        raise ValueError('nonempty published snapshot required')
    normalized_text_paths = set(normalized_text_paths)
    if (not normalized_text_paths <= set(files)
            or any(Path(p).suffix not in ('.py', '.md') for p in normalized_text_paths)):
        raise ValueError('only explicitly declared source/doc text can normalize Git line endings')
    for rel, expected in files.items():
        path = Path(rel)
        if (path.is_absolute() or '..' in path.parts or '\n' in rel or '\r' in rel
                or not (root/path).resolve().is_relative_to(root)
                or not re.fullmatch('[0-9a-f]{64}', expected)):
            raise ValueError('invalid publication binding')
    for prefix in complete_directories:
        if (not prefix or Path(prefix).is_absolute() or '..' in Path(prefix).parts
                or '\n' in prefix or '\r' in prefix):
            raise ValueError('invalid publication directory')
        tracked = subprocess.check_output(
            ['git', 'ls-tree', '-r', '-z', '--name-only', commit, '--', prefix], cwd=root)
        published = {p.decode() for p in tracked.split(b'\0') if p}
        supplied = {p for p in files if p.startswith(prefix.rstrip('/')+'/')}
        if not published or published != supplied:
            raise ValueError('published donor directory coverage differs: '+prefix)
    line_endings = {}
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=root,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        try:
            for rel, expected in sorted(files.items()):
                child.stdin.write((commit+':'+rel+'\n').encode()); child.stdin.flush()
                header = child.stdout.readline().split()
                if len(header) != 3 or header[1] != b'blob':
                    raise ValueError('audited file absent from published snapshot: '+rel)
                size = int(header[2])
                raw = child.stdout.read(size)
                if len(raw) != size or child.stdout.read(1) != b'\n':
                    raise ValueError('incomplete published blob')
                local = (root/rel).read_bytes()
                if hashlib.sha256(local).hexdigest() != expected:
                    raise ValueError('working evidence differs from published snapshot: '+rel)
                published_sha = hashlib.sha256(raw).hexdigest()
                if published_sha != expected:
                    if (rel not in normalized_text_paths
                            or raw.replace(b'\r\n', b'\n') != local.replace(b'\r\n', b'\n')):
                        raise ValueError('working evidence differs from published snapshot: '+rel)
                    line_endings[rel] = {'published_sha256': published_sha,
                                         'frozen_execution_sha256': expected}
        finally:
            child.stdin.close()
        if child.wait() != 0:
            raise ValueError('publication lookup failed')
    return {'commit': commit, 'files_verified': len(files), 'source_line_ending_variants': line_endings,
            'scope': 'Exact donor data bytes and frozen execution hashes; explicitly listed source/doc files '
                     'may differ from Git blobs only by CRLF/LF. Study audit supplies outcome verification.'}
