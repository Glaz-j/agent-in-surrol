"""Express fixed-structure controls consistently in instructions and schema."""
import copy
import json
import re

from repro.skill_group_learning_v3.proposal import SYSTEM, TOOL
from repro.skill_groups.compiler import validate_structure


def validate_candidate_prefix(value, prefix):
    if prefix is not None:
        if not isinstance(prefix, str) or re.fullmatch('[a-z][a-z0-9_]{0,29}', prefix) is None:
            raise ValueError('invalid candidate namespace prefix')
        pattern = re.escape(prefix)+'[a-z0-9_]{1,'+str(40-len(prefix))+'}'
        if any(re.fullmatch(pattern, c['id']) is None for c in value['candidates']):
            raise ValueError('candidate id outside this request namespace')
    return value


def proposal_contract(required_structure=None, *, candidate_prefix=None):
    tool = copy.deepcopy(TOOL)
    system = SYSTEM.replace(
        'Return exactly two candidate structures, each with two to four retained executable versions.',
        'Return exactly two behaviorally distinct candidates, each with two to four retained executable versions.')
    function = tool['function']
    candidate = function['parameters']['properties']['candidates']['items']
    candidate['properties']['id'] = {'type': 'string', 'pattern': '^[a-z][a-z0-9_]{0,39}$'}
    candidate['properties']['versions']['items']['properties']['id'] = {
        'type': 'string', 'pattern': '^[a-z][a-z0-9_]{0,39}$'}
    if candidate_prefix is not None:
        validate_candidate_prefix({'candidates': []}, candidate_prefix)
        candidate['properties']['id']['pattern'] = '^'+re.escape(candidate_prefix)+'[a-z0-9_]{1,'+str(40-len(candidate_prefix))+'}$'
        system += '\nEvery new candidate ID must start with '+candidate_prefix+' and contain at most 40 characters in total. This request namespace is provenance metadata, never a runtime feature.\n'
    function['description'] = 'Two behaviorally distinct candidates with executable conditionally reusable skill versions.'
    if required_structure is None:
        system += '\nStructure is a search variable. Candidates may share boundaries when their executable behavior differs.\n'
    else:
        validate_structure(required_structure)
        fixed = copy.deepcopy(required_structure)
        properties = candidate['properties']['structure']['properties']
        for key, value in fixed.items():
            properties[key] = {'type': 'integer' if type(value) is int else 'string', 'enum': [value]}
        function['description'] = 'Two distinct executable skill candidates under the same required fixed structure.'
        system += ('\nThis is a fixed-structure control. BOTH candidates must use EXACTLY this structure: '
                   +json.dumps(fixed, sort_keys=True)+'.\n'
                   'Optimize executable versions and applicability within that structure. Do not change boundaries, '
                   'statement count or interface mode to make candidates different.\n')
    system += ('Candidate IDs must be new and absent from the supplied reserved/known candidate IDs. '
               'Return-object fields differ by public method: read only fields documented for that method, '
               'using explicit method branches where necessary.\n')
    return system, tool


def validate_required_structure(value, required_structure):
    """Independent local enforcement; never coerce a nonconforming proposal."""
    if required_structure is not None:
        validate_structure(required_structure)
        if any(c['structure'] != required_structure for c in value['candidates']):
            raise ValueError('fixed-structure control changed its structure')
    return value
