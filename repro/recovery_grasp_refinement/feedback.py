"""Reconstruct both branches without inventing outcomes for rejected programs."""
import copy
import json
from pathlib import Path

from repro.program_learning.artifacts import ROOT, read, sha, seal, verify_seal
from repro.recovery_grasp_synthesis import feedback as first
from .packing import pack, unpack
from repro.recovery_grasp_synthesis.proposal import SYSTEM as FIRST_SYSTEM, TOOL as FIRST_TOOL, validate_population

SOURCE, PROOF, FIXED = first.SOURCE, first.PROOF, first.FIXED
GENERATION = ROOT/'runs/recovery-grasp-synthesis-v1-20261116-002'
GENERATION_PROOF = ROOT/'results/recovery-grasp-synthesis-v1-20261116/final-audit.json'
SCREEN = ROOT/'runs/recovery-grasp-synthesis-screen-v1-20261116'
SCREEN_PROOF = ROOT/'results/recovery-grasp-synthesis-screen-v1-20261116/final-audit.json'
DIAGNOSTIC = GENERATION_PROOF.parent/'rejection-diagnostic.json'
DEPENDENCIES = (GENERATION_PROOF, SCREEN_PROOF, DIAGNOSTIC)

TOOL = copy.deepcopy(FIRST_TOOL)
TOOL['function']['parameters']['properties']['programs']['items']['properties']['id'].update(
    pattern='^[a-z][a-z0-9_]{0,39}$', maxLength=40)
SYSTEM = FIRST_SYSTEM + '''

This is a bounded second development iteration. Each identifier must match
^[a-z][a-z0-9_]{0,39}$ and be at most 40 characters. Use short identifiers.
Your exact previous submission and local compiler diagnostics are supplied.
Revise its ideas or replace them; return exactly two new distinct proposals.
The conservative compiler merges possible types across branches and loop
iterations. Do not reuse one variable for both Move and Gripper, and avoid
relying on a loop-stage correlation to justify a type-specific attribute.
Use separate typed variables and explicit sequential stages when helpful.
The compiler and physical API are unchanged; compilation is not efficacy.
robo.state() is an observation: it consumes one public query and ZERO physical
steps. Account for sensing separately; do not subtract a physical step for a
state query. Actual move and gripper steps consume the physical repair budget.
The matched branch receives all previous physical continuations, including
failures. The unfed branch receives only its own code/compiler feedback and no
physical outcome labels. An unexecuted proposal has no physical outcome.
'''


def dataset():
    from scripts import run_grasp_synthesis_screen as screen
    data = first.dataset()
    screen.verify(SCREEN)
    gp = verify_seal(read(GENERATION_PROOF)); sp = verify_seal(read(SCREEN_PROOF))
    diagnostic = verify_seal(read(DIAGNOSTIC))
    if (not gp['complete_accounting'] or not sp['complete_accounting']
            or sp['auditor_sha256'] != sha(screen.__file__)
            or sp['terminal_sha256'] != sha(SCREEN/'results.json')
            or sp['manifest_sha256'] != read(SCREEN/'manifest.json')['sha256']
            or diagnostic['generation_audit_sha256'] != sha(GENERATION_PROOF)):
        raise ValueError('complete first-round generation and screen proofs required')
    for root, proof in ((GENERATION, gp), (SCREEN, sp)):
        for path, h in proof['raw_inputs'].items():
            if sha(root/path) != h: raise ValueError('first-round raw evidence drift')
    prior = {}
    for branch in ('matched', 'unfed'):
        response = read(GENERATION/'proposals'/branch/'response.body')
        value = json.loads(response['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
        prior[branch] = {'exact_previous_submission': value,
            'submission_diagnostic': next(r for r in diagnostic['proposal_validation'] if r['branch'] == branch),
            'compilation_records': [r for r in gp['compilations'] if r['branch'] == branch]}
    cases = copy.deepcopy(data['cases'])
    manifest = read(SCREEN/'manifest.json')
    if len(cases) != len(manifest['cases']): raise ValueError('complete six-case feedback required')
    for item, case in zip(cases, manifest['cases']):
        if item['program'] != case['program'] or item['condition'] != ('fault' if case['parameters']['enabled'] else 'clean'):
            raise ValueError('feedback case ordering differs')
        item['first_round_candidates'] = {}
        for record in sp['records']:
            if record['case'] != case['id'] or not record['arm'].startswith('matched-'): continue
            entry = {'supported': record['supported']}
            if not record['supported']:
                entry['reason'] = record['reason']
            elif record['qualified']:
                entry['qualified'] = True
                entry['trajectory'] = first.trajectory(SCREEN/record['arm']/record['case'])
            else:
                entry.update(qualified=False, runtime_errors=record['runtime_errors'],
                             checks=record['checks'], steps=record['steps'], queries=record['queries'])
            item['first_round_candidates'][record['arm']] = entry
    return seal({'schema': 'grasp-refinement-complete-feedback-v1', 'source_programs': data['source_programs'],
        'baseline': data['baseline'], 'cases': cases, 'previous': prior,
        'dependencies': {p.relative_to(ROOT).as_posix(): sha(p) for p in DEPENDENCIES},
        'inherited_generation_costs': gp['generation_audit']['budget'],
        'inherited_screen_costs': sp['costs']})


def payload(data, matched):
    common = first.payload(data, False)
    packed = pack(data['cases']) if matched else []
    if matched and unpack(packed) != data['cases']: raise ValueError('feedback packing lost cases')
    common['execution_feedback'] = packed
    common['previous_iteration'] = data['previous']['matched' if matched else 'unfed']
    common['iteration'] = 2
    return common
