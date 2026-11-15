"""Two frozen Astra refinement calls: matched feedback versus no new feedback."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest, validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose
from repro.paired.suite import suite_lock
from repro.recovery_joint.feedback import from_published_pilot, request
from repro.recovery_joint.proposal import TOOL, validate_population
from repro.recovery_joint.compiler import application, body_digest
from repro.recovery_joint.model_audit import audit as model_audit
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_joint_pilot import verify as verify_pilot

PILOT = ROOT/'runs/recovery-joint-pilot-v1-20261115'
AUDIT = ROOT/'results/recovery-joint-pilot-v1-20261115/final-audit.json'
CONTEXT = ROOT/'runs/recovery-independent-search-v1-20261115/training-context.json'
PROTOCOL = ROOT/'docs/recovery-joint-refinement-v1.md'
ARMS = ('matched', 'no_new_feedback')


def implementation():
    files = [Path(__file__).resolve(),
             *[ROOT/'repro/recovery_joint'/name for name in
               ('__init__.py', 'feedback.py', 'publication.py', 'proposal.py', 'compiler.py', 'applicability.py', 'model_audit.py')]]
    return {'native_base': native_implementation(),
            'joint_refinement': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def inventory(root):
    # Terminal pilot files are immutable. A lock marker is not research data.
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob('*'))
            if p.is_file() and p.name != '.suite.lock'}


def verify_inventory(root, expected):
    if inventory(root) != expected:
        raise ValueError('audited donor inventory changed')


def planned_requests(views):
    if set(views) != set(ARMS) or 'training_feedback' not in views['matched']:
        raise ValueError('both feedback arms required')
    common = {k: v for k, v in views['matched'].items() if k != 'training_feedback'}
    if common != views['no_new_feedback']:
        raise ValueError('feedback arms differ in outcome-independent inputs')
    # Existing lossless encoder rejects oversize requests, never drops rows.
    return {arm: request(views[arm]) for arm in ARMS}


def behavior_hash(body):
    return digest(ast.dump(ast.parse(body), include_attributes=False))


def validate_new_population(value, view):
    validate_population(value, used_ids=view['used_candidate_ids'])
    old = {behavior_hash(b['body']) for b in view['initial_library']}
    if any(behavior_hash(b['repair_body']) in old for b in value['bodies']):
        raise ValueError('refinement repeats an initial body AST')
    return value


def prepare(out):
    # Require the full audit and all donor bytes to be published unchanged.
    # Subsequent stages verify the exact frozen inventory; native replay need
    # not be repeated for the identical already audited snapshot.
    before = inventory(PILOT)
    export = from_published_pilot(PILOT, AUDIT, read(CONTEXT)['api_reference'])
    verify_inventory(PILOT, before)
    planned = planned_requests(export['views'])
    objects, proof = read(PILOT/'objects.json'), read(AUDIT)
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'feedback-export.json', export)
    write_new(out/'donor-inventory.json', before)
    write_new(out/'base.json', objects['base'])
    for pid in range(3):
        write_new(out/'parents'/f'{pid}.json', read(PILOT/'parents'/f'{pid}.json'))
    for arm, raw in planned.items():
        path = out/'planned'/arm/'request.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-joint-refinement-v1', 'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in (AUDIT, CONTEXT, PROTOCOL)},
        'donor_root': PILOT.relative_to(ROOT).as_posix(), 'arms': list(ARMS),
        'proposal_limits': {'rollout': 0, 'model_call': 2}, 'proposal_owner': 'recovery_joint_refinement_v1',
        'timeout_s': 300, 'native_attempts': 0, 'requests_per_arm': 1, 'bodies_per_request': 2,
        'request_bytes': {arm: len(raw) for arm, raw in planned.items()},
        'inherited_costs': {'pilot_native': proof['paid_native_costs'],
                            'initial_generation': proof['inherited_generation_cost']},
        'scope': 'One refinement round with one call per feedback arm, not independent-search replication '
                 'or a performance result. Both prompts share the complete initial library and fixed sources. '
                 'Matched feedback contains development only; all donor files were frozen after a complete audit. '
                 'Calls have equal model/output ceilings, not equal realized input tokens. No retries or output edits.'}))
    print(json.dumps({'prepared': True, 'request_bytes': {k: len(v) for k, v in planned.items()},
                      'model_calls_max': 2, 'native_attempts': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(ARMS):
        raise ValueError('refinement implementation or arms changed')
    for root, entries in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in entries.items():
            if sha(root/rel) != expected:
                raise ValueError('frozen refinement input changed: '+rel)
    verify_inventory(ROOT/m['donor_root'], read(out/'donor-inventory.json'))
    verify_pilot(PILOT)
    for pid in range(3):
        validate_program(read(out/'parents'/f'{pid}.json'))
    export = read(out/'feedback-export.json')
    if (export['host']['pilot_audit_sha256'] != sha(AUDIT)
            or export['host']['pilot_terminal_sha256'] != sha(PILOT/'results.json')
            or export['host']['pilot_manifest_sha256'] != verify_seal(read(PILOT/'manifest.json'))['sha256']):
        raise ValueError('training export audit ancestry differs')
    for arm, raw in planned_requests(export['views']).items():
        if raw != (out/'planned'/arm/'request.json').read_bytes() or len(raw) != m['request_bytes'][arm]:
            raise ValueError('planned request differs from frozen view')
    return m


def compilations(out, arm, submission):
    ref = {'path': (out/'proposals'/arm/'submission.json').relative_to(ROOT).as_posix(),
           'sha256': sha(out/'proposals'/arm/'submission.json')}
    base = read(out/'base.json')
    result = {}
    for body in submission['bodies']:
        parents = {}
        for pid in range(3):
            try:
                app = application(read(out/'parents'/f'{pid}.json'), base, ref,
                                  body=body['repair_body'], candidate_id=body['id'], fixed_monitor='True')
                parents[str(pid)] = {'status': 'compiled', 'application': app}
            except (ValueError, TypeError, SyntaxError) as exc:
                parents[str(pid)] = {'status': 'compilation_rejected', 'error_type': type(exc).__name__}
        result[body['id']] = {'body_sha256': body_digest(body['repair_body']),
                              'behavior_sha256': behavior_hash(body['repair_body']), 'parents': parents}
    return result


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    views = read(out/'feedback-export.json')['views']
    key = Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    with suite_lock(out):
        ledger = BudgetLedger(out/'proposal-budget', m['proposal_limits'], owner=m['proposal_owner'], create=True)
        statuses = {}
        # The second arm does not receive the first response or its compilation.
        for arm in ARMS:
            result = propose((out/'planned'/arm/'request.json').read_bytes(), TOOL,
                             out/'proposals'/arm, ledger, lambda v: validate_new_population(v, views[arm]),
                             api_key=key, timeout_s=m['timeout_s'])
            statuses[arm] = result['status']
            print(json.dumps({'arm': arm, 'proposal_status': result['status'], 'tokens': result['tokens']}), flush=True)
        compiled = {arm: compilations(out, arm, read(out/'proposals'/arm/'submission.json'))
                    if statuses[arm] == 'valid_proposal' else {} for arm in ARMS}
        write_new(out/'compilations.json', compiled)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'proposal_result_hashes': {a: sha(out/'proposals'/a/'result.json') for a in ARMS},
            'compilations_sha256': sha(out/'compilations.json'), 'budget': ledger.summary()})


def report(out, destination):
    m = verify(out)
    terminal, views = read(out/'results.json'), read(out/'feedback-export.json')['views']
    proof = model_audit(out, limits=m['proposal_limits'], owner=m['proposal_owner'])
    if (terminal['manifest_sha256'] != m['sha256'] or terminal['budget'] != proof['budget']
            or proof['budget']['unsettled'] or proof['budget']['consumed'] != m['proposal_limits']
            or proof['model_attempts_verified'] != 2
            or {c['path'] for c in proof['calls']} != {'proposals/'+a for a in ARMS}
            or terminal['proposal_result_hashes'] != {a: sha(out/'proposals'/a/'result.json') for a in ARMS}
            or terminal['compilations_sha256'] != sha(out/'compilations.json')):
        raise ValueError('refinement accounting differs')
    compiled, arms = {}, {}
    for arm in ARMS:
        d = out/'proposals'/arm
        r = read(d/'result.json')
        if (d/'request.body.json').read_bytes() != (out/'planned'/arm/'request.json').read_bytes():
            raise ValueError('sent request differs from planned arm')
        value = validate_new_population(read(d/'submission.json'), views[arm]) if r['status'] == 'valid_proposal' else None
        compiled[arm] = compilations(out, arm, value) if value is not None else {}
        arms[arm] = {'proposal_status': r['status'], 'tokens': r['tokens'], 'wall_s': r['wall_s'],
                     'compilable_bodies': [bid for bid, c in compiled[arm].items()
                                          if all(p['status'] == 'compiled' for p in c['parents'].values())]}
    if compiled != read(out/'compilations.json'):
        raise ValueError('refinement compilation reconstruction differs')
    overlap = sorted({v['behavior_sha256'] for v in compiled['matched'].values()} &
                     {v['behavior_sha256'] for v in compiled['no_new_feedback'].values()})
    result = {'schema': 'recovery-joint-refinement-audit-v1', 'audit_valid': True,
              'complete_valid': proof['unknown_token_attempts'] == 0,
              'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'),
              'auditor_sha256': sha(__file__), 'generation_audit': proof, 'arms': arms,
              'cross_arm_identical_asts': overlap, 'inherited_costs': m['inherited_costs'],
              'new_native_attempts': 0, 'new_model_attempts': 2, 'scope': m['scope']}
    write_new(destination, result)
    print(json.dumps({k: result[k] for k in ('audit_valid', 'complete_valid', 'arms', 'cross_arm_identical_asts')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--run', action='store_true')
    group.add_argument('--report', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('refinement run must be inside repository runs')
    if args.run:
        run(out)
    elif args.report:
        report(out, args.report.resolve())
    else:
        prepare(out)


if __name__ == '__main__':
    main()
