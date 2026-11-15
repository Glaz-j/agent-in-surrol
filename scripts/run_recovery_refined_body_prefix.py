"""Two-seed native prefix with a frozen ten-seed continuation/test plan."""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest, validate_program
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_joint import engine
from repro.recovery_joint.model_audit import audit as generation_audit
from repro.recovery_refinement import domain
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_monitor_factorial import FIXED
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_joint_refinement import compilations

PILOT = ROOT/'runs/recovery-joint-pilot-v1-20261115'
REFINEMENT = ROOT/'runs/recovery-joint-refinement-v1-20261115'
GEN_AUDIT = ROOT/'results/recovery-joint-refinement-v1-20261115/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-refined-body-study-v1.md'


def implementation():
    files = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_refined_body_prefix.py',
             *sorted((ROOT/'repro/recovery_refinement').glob('*.py')),
             *[ROOT/'repro/recovery_joint'/n for n in
               ('__init__.py', 'engine.py', 'compiler.py', 'evidence.py', 'applicability.py', 'anchored.py', 'portfolio.py', 'model_audit.py')],
             ROOT/'repro/recovery_search/engine.py', ROOT/'repro/recovery_search/execution_audit.py',
             ROOT/'scripts/report_recovery_joint_pilot.py', ROOT/'scripts/run_recovery_joint_refinement.py']
    return {'native_base': native_implementation(),
            'refined_body_prefix': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def input_objects():
    verify_pilot_inputs()
    proof, terminal = read(GEN_AUDIT), read(REFINEMENT/'results.json')
    manifest = verify_seal(read(REFINEMENT/'manifest.json'))
    if (not proof.get('audit_valid') or not proof.get('complete_valid')
            or proof['terminal_sha256'] != sha(REFINEMENT/'results.json')
            or proof['manifest_sha256'] != manifest['sha256']
            or proof['auditor_sha256'] != sha(ROOT/'scripts/run_recovery_joint_refinement.py')):
        raise ValueError('completed audited refinement required')
    reconstructed = generation_audit(REFINEMENT, limits=manifest['proposal_limits'], owner=manifest['proposal_owner'])
    if reconstructed != proof['generation_audit']:
        raise ValueError('refinement generation evidence changed')
    initial = read(PILOT/'objects.json')
    base = read(REFINEMENT/'base.json')
    if sha(REFINEMENT/'base.json') != manifest['inputs']['base.json'] or initial['base'] != base:
        raise ValueError('fixed base differs from refinement inputs')
    bodies = copy.deepcopy(initial['bodies'])
    for body in bodies:
        if body['origin'] == 'generated':
            body['origin'] = 'initial'
    compiled = read(REFINEMENT/'compilations.json')
    if sha(REFINEMENT/'compilations.json') != terminal['compilations_sha256']:
        raise ValueError('refinement compilation evidence differs')
    dispositions = {}
    for arm in ('matched', 'no_new_feedback'):
        directory = REFINEMENT/'proposals'/arm
        result = read(directory/'result.json')
        if sha(directory/'result.json') != terminal['proposal_result_hashes'][arm]:
            raise ValueError('refinement proposal result differs')
        dispositions[arm] = {'proposal_status': result['status'], 'bodies': {}}
        if result['status'] != 'valid_proposal':
            continue
        submission = read(directory/'submission.json')
        if sha(directory/'submission.json') != result['submission_sha256'] or compilations(REFINEMENT, arm, submission) != compiled[arm]:
            raise ValueError('refinement submitted or compiled body changed')
        for i, item in enumerate(submission['bodies']):
            valid = all(p['status'] == 'compiled' for p in compiled[arm][item['id']]['parents'].values())
            dispositions[arm]['bodies'][item['id']] = 'compiled' if valid else 'compilation_rejected'
            if valid:
                bodies.append({'id': ('matched_' if arm == 'matched' else 'unfed_')+str(i),
                               'proposal_id': item['id'], 'body': item['repair_body'], 'origin': arm,
                               'ref': {'path': (directory/'submission.json').relative_to(ROOT).as_posix(),
                                       'sha256': sha(directory/'submission.json')}})
    if not any(b['origin'] in ('matched', 'no_new_feedback') for b in bodies):
        raise ValueError('no executable refined body; do not pay to rerun only old controls')
    pilot_proof = read(ROOT/'results/recovery-joint-pilot-v1-20261115/final-audit.json')
    return {'base': base, 'bodies': bodies, 'generation_dispositions': dispositions,
            'inherited_costs': {'initial_generation': initial['inherited_generation_cost'],
                                'pilot_native': pilot_proof['paid_native_costs'],
                                'refinement_generation': proof['generation_audit'],
                                'other_research_overhead_ref': 'results/recovery-context-preflight-v1-20261115/final-audit.json',
                                'scope': 'Known shared generation and pilot costs; other historical program-discovery '
                                         'costs remain in upstream references, not claimed to be zero.'}}


def verify_pilot_inputs():
    """Bind inherited body bytes and every parent to the completed pilot audit."""
    manifest = verify_seal(read(PILOT/'manifest.json'))
    proof = read(ROOT/'results/recovery-joint-pilot-v1-20261115/final-audit.json')
    if (not proof.get('audit_valid') or not proof.get('complete_valid')
            or proof['manifest_sha256'] != manifest['sha256']
            or proof['terminal_sha256'] != sha(PILOT/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/report_recovery_joint_pilot.py')):
        raise ValueError('audited initial pilot required')
    for rel in ['objects.json', *[f'parents/{i}.json' for i in range(13)]]:
        if sha(PILOT/rel) != manifest['inputs'][rel]:
            raise ValueError('inherited pilot input changed: '+rel)
    for body in read(PILOT/'objects.json')['bodies']:
        if sha(ROOT/body['ref']['path']) != body['ref']['sha256']:
            raise ValueError('inherited body source changed')
    return manifest


def seed_inventory(planned):
    seeds = {c['seed'] for c in planned}
    inventory = {}
    def visit(value, key=''):
        if isinstance(value, dict):
            for k, v in value.items():
                visit(v, k)
        elif isinstance(value, list):
            for v in value:
                visit(v, key)
        elif 'seed' in key.lower() and type(value) is int and value in seeds:
            raise ValueError('planned seed collides with a prior manifest')
    for path in sorted((ROOT/'runs').glob('*/manifest.json')):
        visit(read(path))
        inventory[path.relative_to(ROOT).as_posix()] = sha(path)
    return {'reserved_seeds': sorted(seeds), 'root_manifests': inventory,
            'scope': 'Explicit seeds in root manifests; full downstream cases reserved, no final outcomes observed.'}


def prepare(out):
    objects = input_objects()
    parents = {i: read(PILOT/'parents'/f'{i}.json') for i in range(13)}
    for parent in parents.values():
        validate_program(parent)
    planned = domain.cases(parents)
    inventory = seed_inventory(planned)
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'objects.json', objects)
    write_new(out/'seed-inventory.json', inventory)
    for i, parent in parents.items():
        write_new(out/'parents'/f'{i}.json', parent)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [GEN_AUDIT, PROTOCOL, REFINEMENT/'manifest.json', REFINEMENT/'results.json',
                REFINEMENT/'compilations.json', REFINEMENT/'base.json', PILOT/'manifest.json', PILOT/'objects.json', PILOT/'results.json',
                ROOT/'results/recovery-joint-pilot-v1-20261115/final-audit.json',
                ROOT/'results/recovery-context-preflight-v1-20261115/final-audit.json']
    external += [p for p in (REFINEMENT/'proposals').rglob('*') if p.is_file()]
    external += [ROOT/b['ref']['path'] for b in objects['bodies']]
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-refined-body-prefix-v1', 'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': planned, 'arms': list(domain.ARMS), 'full_study_attempt_ceilings': domain.limits(),
        'limits': {'rollout': domain.limits()['prefix'], 'model_call': 0},
        'budget_owner': 'recovery_refined_body_prefix_v1', 'workers': 2, 'watchdog_s': 180,
        'model_timeout_s': 75, 'applicability_fit': {'max_depth': 3, 'min_leaf_clusters': 2, 'margin': 0.},
        'gate_step_reduction': .10,
        'scope': 'Two-seed development prefix plus twelve-case development validation for new recovery bodies. '
                 'The full ten-seed training, calibration and 100-normal/120-perturbed screening plan is frozen '
                 'but not executed here. Extension requires an audited positive gate and a separate continuation '
                 'manifest preserving these cases and methodological components.'}))
    print(json.dumps({'prepared': True, 'bodies': len(objects['bodies']), 'prefix_training_scenes': 6,
                      'validation_scenes': 12, 'prefix_attempt_cap': domain.limits()['prefix'],
                      'reserved_final_normal_scenes': 100, 'new_model_requests': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('refined-body prefix implementation drift')
    for root, bindings in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in bindings.items():
            if sha(root/rel) != expected:
                raise ValueError('refined-body prefix input drift: '+rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    objects = read(out/'objects.json')
    train = [c for c in m['cases'] if c['phase'] == 'prefix']
    gate = [c for c in m['cases'] if c['phase'] == 'gate']
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        records, samples = {}, {}
        for body in objects['bodies']:
            name = body['id']
            records[name] = engine.collect_body(out, m, train, name, body['body'], objects['base'], body['ref'], ledger)
            sample_path = out/'learning'/name/'samples.json'
            samples[name] = read(sample_path) if sample_path.exists() else []
            print(json.dumps({'body': name, 'status': records[name]['status'],
                              'positive_samples': records[name].get('positive_samples')}), flush=True)
        specs = domain.libraries(objects, records, samples)
        apps = {arm: domain.applications(out, gate, objects, specs[arm], ref, arm) for arm in domain.ARMS}
        write_new(out/'gate-plan.json', seal({'specs': specs, 'ref': ref,
            'program_sha256': {arm: {str(pid): app['program']['sha256'] for pid, app in group.items()}
                              for arm, group in apps.items()},
            'scope': 'All six validation controllers compiled and sealed before first gate outcome.'}))
        for arm in domain.ARMS:
            engine.matrix(out, m, gate, 'gate/'+arm, apps[arm], FIXED, ledger)
        write_new(out/'results.json', {'status': 'finished_prefix', 'manifest_sha256': m['sha256'],
            'record_sha256': {name: sha(out/'learning'/name/'record.json') for name in records},
            'gate_plan_sha256': sha(out/'gate-plan.json'),
            'gate_matrices': {arm: sha(out/'matrices/gate'/f'{arm}.json') for arm in domain.ARMS},
            'budget': ledger.summary(), 'full_ten_seed_training_complete': False, 'final_screening_complete': False})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('prefix study must be inside repository runs')
    run(out) if args.run else prepare(out)


if __name__ == '__main__':
    main()
