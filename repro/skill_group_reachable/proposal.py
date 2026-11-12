"""Validate native candidate bodies with suite-preserving compilation."""
import ast
import re
from repro.program_learning.artifacts import digest
from repro.skill_groups.compiler import validate_structure
from repro.skill_groups.versions import validate_version
from repro.skill_group_reachability.compiler import compile_groups
from repro.skill_group_contracts.proposal import proposal_contract, validate_required_structure, validate_candidate_prefix


def executable_signature(candidate):
    return digest({'structure': {**candidate['structure'],
        'cut_expression': ast.dump(ast.parse(candidate['structure']['cut_expression'], mode='eval'), include_attributes=False)},
        'versions': sorted((v['scope'], ast.dump(ast.parse(v['applicability'], mode='eval'), include_attributes=False),
                            ast.dump(ast.parse(v['body']), include_attributes=False)) for v in candidate['versions'])})


def validate_population(value, parents, *, known_candidates=(), known_versions=None):
    known_versions = known_versions or {}
    if type(value) is not dict or set(value) != {'candidates'} or type(value['candidates']) is not list or len(value['candidates']) != 2:
        raise ValueError('two group candidates required')
    candidate_ids, signatures, new_versions = set(), set(), {}
    scopes = {'ecm' if p['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm' for p in parents.values()}
    for c in value['candidates']:
        if type(c) is not dict or set(c) != {'id', 'parents', 'structure', 'versions', 'rationale'}: raise ValueError('group candidate fields')
        if not isinstance(c['id'], str) or re.fullmatch('[a-z][a-z0-9_]{0,39}', c['id']) is None or c['id'] in set(known_candidates) | candidate_ids:
            raise ValueError('new unique candidate id required')
        candidate_ids.add(c['id'])
        if type(c['parents']) is not list or len(set(c['parents'])) != len(c['parents']) or not set(c['parents']) <= set(known_candidates):
            raise ValueError('candidate ancestry differs')
        if not isinstance(c['rationale'], str) or not c['rationale'].strip(): raise ValueError('candidate rationale required')
        validate_structure(c['structure'])
        if type(c['versions']) is not list or not 2 <= len(c['versions']) <= 4: raise ValueError('two to four retained versions')
        local_ids, local_bodies = set(), set()
        for v in c['versions']:
            validate_version(v, known_versions)
            if any(isinstance(n, ast.Constant) and isinstance(n.value, str) and
                   any(prefix in n.value for prefix in ('GROUP_ENTRY', 'GROUP_DISPATCH', 'GROUP_RETURN'))
                   for n in ast.walk(ast.parse(v['body']))):
                raise ValueError('reserved execution evidence labels in version body')
            if any(isinstance(n, ast.Constant) and n.value == 'key' for source in (v['applicability'], v['body']) for n in ast.walk(ast.parse(source))):
                raise ValueError('group hashes are not admissible version features')
            if v['scope'] not in scopes: raise ValueError('version has no supplied native interface')
            if v['id'] in local_ids: raise ValueError('duplicate retained version id')
            local_ids.add(v['id'])
            if v['id'] in known_versions and v != known_versions[v['id']]: raise ValueError('existing version changed in place')
            if v['id'] in new_versions and v != new_versions[v['id']]: raise ValueError('ambiguous new version identity')
            new_versions[v['id']] = v
            body = digest({'scope': v['scope'], 'guard': ast.dump(ast.parse(v['applicability'], mode='eval'), include_attributes=False),
                           'body': ast.dump(ast.parse(v['body']), include_attributes=False)})
            if body in local_bodies: raise ValueError('renamed identical retained behavior')
            local_bodies.add(body)
        signature = executable_signature(c)
        if signature in signatures: raise ValueError('renamed identical joint candidate')
        signatures.add(signature)
        # Validate actual native callback/interface flow, not only standalone ASTs.
        for parent in parents.values():
            scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
            for v in c['versions']:
                if v['scope'] == scope:
                    compile_groups(parent, c['structure'], c['versions'], {'kind': 'group_proposal_validation', 'candidate': c['id']},
                                   {'kind': 'fixed', 'version': v['id']})
    return value
