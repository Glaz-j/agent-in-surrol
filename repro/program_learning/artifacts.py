"""Immutable native-program artifacts, with explicit original/candidate lineage."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    0: 'results/offline-source-20261107/fixed-cells-seed0.json',
    1: 'results/efficiency-recovery-20261112/sources/native-seed1.json',
    2: 'results/efficiency-recovery-20261112/sources/native-seed2.json',
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def seal(value):
    if 'sha256' in value:
        raise ValueError('cannot reseal an existing artifact')
    return {**copy.deepcopy(value), 'sha256': digest(value)}


def verify_seal(value):
    if value.get('sha256') != digest({k:v for k,v in value.items() if k != 'sha256'}):
        raise ValueError('artifact digest mismatch')
    return value


def repository_path(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT) or Path(relative).is_absolute():
        raise ValueError('artifact path must be repository relative')
    return path


def original_program(source, task):
    path = SOURCES[source]
    bundle = read(ROOT / path)
    policy = bundle['policies'][task]
    return seal({
        'schema': 'program-learning-program-v1', 'kind': 'original',
        'source': source, 'task': task, 'bundle_path': path,
        'bundle_file_sha256': sha(ROOT / path),
        'source_policy_sha256': digest(policy),
        'responses': copy.deepcopy(policy['responses']),
        'max_episode_steps': policy['execution']['max_episode_steps'],
        'parent_program_sha256': None, 'proposal_refs': [],
    })


def validate_program(program, *, verify_native=False):
    verify_seal(program)
    if program['schema'] != 'program-learning-program-v1':
        raise ValueError('unknown program artifact')
    path = repository_path(program['bundle_path'])
    if sha(path) != program['bundle_file_sha256']:
        raise ValueError('source file changed')
    bundle = read(path)
    source = bundle['policies'][program['task']]
    if digest(source) != program['source_policy_sha256']:
        raise ValueError('source policy changed')
    if program['max_episode_steps'] != source['execution']['max_episode_steps']:
        raise ValueError('task horizon changed')
    if program['source'] not in SOURCES or program['bundle_path'] != SOURCES[program['source']]:
        raise ValueError('source identity mismatch')
    if program['kind'] == 'original':
        if (program['responses'] != source['responses'] or program['parent_program_sha256'] is not None
                or program['proposal_refs']):
            raise ValueError('original sequence was modified')
    elif program['kind'] == 'candidate':
        # Candidate code must pass the existing conservative native/API checker.
        # Its raw before/after ancestry is additionally checked by the study audit.
        from repro.repair.candidate import validate_candidate, candidate_responses
        candidate = validate_candidate(program['candidate'])
        if (program['responses'] != candidate_responses(candidate)
                or candidate['task'] != program['task']
                or candidate['source_bundle_sha256'] != bundle['bundle_sha256']
                or not program['parent_program_sha256'] or not program['proposal_refs']):
            raise ValueError('candidate representation or provenance mismatch')
    else:
        raise ValueError('unknown program kind')
    if verify_native:
        from repro.confirmation.program import verify_source
        verify_source(bundle)
    return bundle, source
