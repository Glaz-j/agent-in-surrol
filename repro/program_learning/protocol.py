"""Executable preflight protocol; study learning manifests are separate."""
from pathlib import Path

from .artifacts import ROOT, read, sha, seal, verify_seal, repository_path

BASELINE = 'results/normal-extension-v1-20261112/balanced-normal-final.json'
RUNTIME_FILES = (
    'repro/program_learning/__init__.py',
    'repro/program_learning/artifacts.py',
    'repro/program_learning/protocol.py',
    'repro/program_learning/episode.py',
    'scripts/run_program_learning_preflight.py',
)


def runtime_identity():
    from repro.confirmation.protocol import implementation
    return {'native_dependencies': implementation(),
            'program_learning_executor': {p: sha(ROOT/p) for p in RUNTIME_FILES}}


def validate_manifest(path):
    from repro.paired.suite import TASKS
    m = verify_seal(read(path))
    if m['schema'] != 'program-learning-preflight-v1' or m['stage'] != 'parity_only':
        raise ValueError('unknown preflight')
    if m['implementation'] != runtime_identity():
        raise ValueError('preflight implementation drift')
    if sha(ROOT/BASELINE) != m['baseline_sha256']:
        raise ValueError('baseline drift')
    expected = {(s,t,r) for s in (0,1,2) for t in m['tasks'] for r in (0,)}
    expected |= {(0,t,1) for t in m['tasks']}
    got = {(c['source'],c['task'],c['replicate']) for c in m['cases']}
    if (tuple(m['tasks']) != TASKS or len(m['cases']) != 40 or got != expected
            or len({c['id'] for c in m['cases']}) != 40
            or m['workers'] != 4 or m['watchdog_s'] != 150 or m['model_calls'] != 0):
        raise ValueError('incomplete or duplicate parity matrix')
    for c in m['cases']:
        if c['id'] != f"{c['task']}_r{c['source']}_repeat{c['replicate']}":
            raise ValueError('case id mismatch')
        if c['seed'] != 1000 or c['condition'] != 'clean':
            raise ValueError('parity scene differs')
        p = repository_path(c['program_path'])
        if sha(p) != c['program_file_sha256']:
            raise ValueError('program artifact drift')
    return m
