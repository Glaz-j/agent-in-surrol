"""Isolate identifier constraints and retain every failed-contract cost."""
import copy
import json

from repro.program_learning.artifacts import ROOT, read, sha, seal, verify_seal
from repro.recovery_grasp_refinement import feedback as previous
from repro.recovery_grasp_synthesis.proposal import TOOL as ORIGINAL_TOOL

SOURCE, PROOF, FIXED = previous.SOURCE, previous.PROOF, previous.FIXED
SYSTEM, payload, validate_population = previous.SYSTEM, previous.payload, previous.validate_population
FAILED = ROOT/'runs/recovery-grasp-refinement-v1-20261116'
FAILED_PROOF = ROOT/'results/recovery-grasp-refinement-v1-20261116/final-audit.json'
DEPENDENCIES = (*previous.DEPENDENCIES, FAILED_PROOF)

# deepcopy preserves aliases within the original schema graph. Independently
# copy each property before adding an identifier-only constraint.
TOOL = copy.deepcopy(ORIGINAL_TOOL)
entry = TOOL['function']['parameters']['properties']['programs']['items']
entry['properties'] = {k: copy.deepcopy(v) for k, v in entry['properties'].items()}
entry['properties']['id'].update(pattern='^[a-z][a-z0-9_]{0,39}$', maxLength=40)


def dataset():
    data = previous.dataset(); proof = verify_seal(read(FAILED_PROOF))
    if not proof['complete_accounting'] or proof['accepted_requests'] != 0 or proof['compiled'] != 0:
        raise ValueError('complete failed-contract accounting required')
    for name, h in proof['raw_inputs'].items():
        if sha(FAILED/name) != h: raise ValueError('failed-contract evidence drift')
    for branch in ('matched', 'unfed'):
        request = read(FAILED/'planned'/branch/'request.json')
        props = request['tools'][0]['function']['parameters']['properties']['programs']['items']['properties']
        if not all(v.get('maxLength') == 40 and v.get('pattern') == '^[a-z][a-z0-9_]{0,39}$' for v in props.values()):
            raise ValueError('failed request does not reproduce documented schema bug')
    data = {k: v for k, v in data.items() if k != 'sha256'}
    data['schema'] = 'grasp-refinement-schema-corrected-feedback-v2'
    data['inherited_contract_error_costs'] = proof['generation_audit']['budget']
    data['dependencies'][FAILED_PROOF.relative_to(ROOT).as_posix()] = sha(FAILED_PROOF)
    return seal(data)


def check_request_identity(request, branch):
    old = read(FAILED/'planned'/branch/'request.json')
    new = json.loads(request)
    if {k: v for k, v in old.items() if k != 'tools'} != {k: v for k, v in new.items() if k != 'tools'}:
        raise ValueError('schema correction changed messages or model controls')
    expected = copy.deepcopy(old['tools'])
    props = expected[0]['function']['parameters']['properties']['programs']['items']['properties']
    for name, field in props.items():
        if name != 'id':
            field.pop('maxLength'); field.pop('pattern')
    if expected != new['tools']:
        raise ValueError('schema correction changed more than non-identifier constraints')
