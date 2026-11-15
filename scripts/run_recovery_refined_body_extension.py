"""Conditional remaining-eight-seed training and frozen final evaluation."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_joint import engine
from repro.recovery_refinement import domain
from repro.recovery_refinement.gate import decide
from repro.recovery_extension.training import merge
from scripts.run_monitor_factorial import FIXED
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_refined_body_prefix import verify as verify_prefix, implementation as prefix_implementation

PROTOCOL = ROOT/'docs/recovery-refined-body-extension-v1.md'


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_refined_body_extension.py',
             *sorted((ROOT/'repro/recovery_extension').glob('*.py'))]
    return {'frozen_prefix': prefix_implementation(),
            'extension': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def admission(prefix, audit_path):
    m = verify_prefix(prefix)
    proof, terminal = read(audit_path), read(prefix/'results.json')
    if (proof['schema'] != 'recovery-refined-body-prefix-audit-v1' or not proof['audit_valid']
            or not proof['complete_valid'] or proof['terminal_sha256'] != sha(prefix/'results.json')
            or proof['manifest_sha256'] != m['sha256']
            or proof['auditor_sha256'] != sha(ROOT/'scripts/report_recovery_refined_body_prefix.py')
            or terminal['manifest_sha256'] != m['sha256']):
        raise ValueError('complete valid prefix audit required before expansion')
    matrices = {}
    for arm in domain.ARMS:
        p = prefix/'matrices/gate'/f'{arm}.json'
        if sha(p) != terminal['gate_matrices'][arm]:
            raise ValueError('gate matrix changed')
        matrices[arm] = read(p)
    objects = read(prefix/'objects.json')
    plan = verify_seal(read(prefix/'gate-plan.json'))
    if sha(prefix/'gate-plan.json') != terminal['gate_plan_sha256']:
        raise ValueError('gate plan changed')
    decisions = {}
    for arm, origin in (('matched_library', 'matched'), ('no_new_feedback_library', 'no_new_feedback')):
        events = domain.body_events(prefix, matrices[arm], plan['specs'][arm])
        if events != proof['body_events'][arm]:
            raise ValueError('gate body attribution changed')
        decisions[arm] = decide(matrices[arm], {a: matrices[a] for a in ('simple', 'fixed_library')}, events,
            [b['id'] for b in objects['bodies'] if b['origin'] == origin], training_valid=True,
            minimum_step_reduction=m['gate_step_reduction'])
    eligible = any(d['eligible'] for d in decisions.values())
    if decisions != proof['expansion_decisions'] or eligible != proof['expand_both_feedback_arms']:
        raise ValueError('expansion decision reconstruction differs')
    if not eligible:
        raise ValueError('prefix gate closed; extension is not admitted')
    return m, proof


def phase_evidence(root, bodies, terminal=None):
    records, samples = {}, {}
    for body in bodies:
        name = body['id']
        directory = root/'learning'/name
        if terminal is not None and sha(directory/'record.json') != terminal['record_sha256'][name]:
            raise ValueError('prefix training record changed')
        records[name] = read(directory/'record.json')
        samples[name] = read(directory/'samples.json') if (directory/'samples.json').exists() else []
    return records, samples


def prepare(out, prefix, audit_path):
    m, proof = admission(prefix, audit_path)
    published(prefix, 'manifest.json')
    published(prefix, 'results.json')
    published(audit_path.parent, audit_path.name)
    objects = read(prefix/'objects.json')
    source_files = [audit_path, PROTOCOL, prefix/'manifest.json', prefix/'results.json', prefix/'objects.json', prefix/'gate-plan.json']
    source_files += [prefix/'matrices/gate'/f'{arm}.json' for arm in domain.ARMS]
    source_files += [prefix/'learning'/b['id']/name for b in objects['bodies'] for name in ('record.json', 'samples.json')]
    source = {'root': prefix.relative_to(ROOT).as_posix(), 'audit_path': audit_path.relative_to(ROOT).as_posix(),
              'audit_sha256': sha(audit_path), 'prefix_native_costs': proof['new_native_costs'],
              'inherited_costs': proof['inherited_costs']}
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'objects.json', objects)
    write_new(out/'source-run.json', source)
    for pid in range(13):
        p = prefix/'parents'/f'{pid}.json'
        write_new(out/'parents'/f'{pid}.json', read(p))
        source_files.append(p)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-refined-body-extension-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in source_files},
        'prefix_manifest_sha256': m['sha256'], 'cases': m['cases'], 'arms': m['arms'],
        'limits': {'rollout': m['full_study_attempt_ceilings']['extension'], 'model_call': 0},
        'budget_owner': 'recovery_refined_body_extension_v1',
        'workers': m['workers'], 'watchdog_s': m['watchdog_s'], 'model_timeout_s': m['model_timeout_s'],
        'applicability_fit': m['applicability_fit'], 'deployment_ref': read(prefix/'gate-plan.json')['ref'],
        'calibration_rule': 'Diagnostic only. Seal all controllers before calibration; no outcome-based selection or refit.',
        'scope': 'Conditional continuation of the exact reserved ten-seed plan. Both feedback arms receive '
                 'equal scene budgets. Prefix data is reused once and charged separately. Evaluate six '
                 'sealed methods on 18 calibration cases and 100 normal plus 120 perturbation cases; '
                 'four ECM tasks retain original code. No fresh failure family or independent-search claim.'}))
    print(json.dumps({'prepared': True, 'extension_training_scenes': 24, 'calibration_cases_per_arm': 18,
                      'final_normal_cases_per_arm': 100, 'final_perturbed_cases_per_arm': 120, 'model_calls': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('extension implementation drift')
    for root, mapping in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in mapping.items():
            if sha(root/rel) != expected:
                raise ValueError('extension frozen input drift: '+rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    source, objects = read(out/'source-run.json'), read(out/'objects.json')
    prefix = ROOT/source['root']
    admitted, _ = admission(prefix, ROOT/source['audit_path'])
    if admitted['sha256'] != m['prefix_manifest_sha256'] or admitted['cases'] != m['cases']:
        raise ValueError('reserved prefix plan differs')
    train = [c for c in m['cases'] if c['phase'] == 'extension']
    deployed = [c for c in m['cases'] if c['phase'] in ('calibration', 'screening')]
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        for body in objects['bodies']:
            record = engine.collect_body(out, m, train, body['id'], body['body'], objects['base'], body['ref'], ledger)
            print(json.dumps({'body': body['id'], 'status': record['status']}), flush=True)
        pr, ps = phase_evidence(prefix, objects['bodies'], read(prefix/'results.json'))
        er, es = phase_evidence(out, objects['bodies'])
        records, samples = merge(objects, m['cases'], pr, ps, er, es, m['applicability_fit'])
        for name in records:
            write_new(out/'combined'/name/'record.json', records[name])
            write_new(out/'combined'/name/'samples.json', samples[name])
        specs = domain.libraries(objects, records, samples)
        apps = {arm: domain.applications(out, deployed, objects, specs[arm], m['deployment_ref'], arm) for arm in domain.ARMS}
        write_new(out/'deployment-plan.json', seal({'specs': specs, 'ref': m['deployment_ref'],
            'program_sha256': {arm: {str(pid): app['program']['sha256'] for pid, app in group.items()} for arm, group in apps.items()},
            'calibration_rule': m['calibration_rule']}))
        for phase in ('calibration', 'screening'):
            cases = [c for c in deployed if c['phase'] == phase]
            pids = {c['program'] for c in cases}
            for arm in domain.ARMS:
                engine.matrix(out, m, cases, phase+'/'+arm, {pid: apps[arm][pid] for pid in pids}, FIXED, ledger)
        write_new(out/'results.json', {
            'status': 'finished_extension', 'manifest_sha256': m['sha256'],
            'record_sha256': {name: sha(out/'learning'/name/'record.json') for name in records},
            'combined_record_sha256': {name: sha(out/'combined'/name/'record.json') for name in records},
            'deployment_plan_sha256': sha(out/'deployment-plan.json'),
            'matrices': {phase+'/'+arm: sha(out/'matrices'/phase/f'{arm}.json')
                         for phase in ('calibration', 'screening') for arm in domain.ARMS},
            'budget': ledger.summary(), 'full_ten_seed_training_complete': all(r['status'] == 'fitted' for r in records.values()),
            'final_screening_complete': True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prefix', type=Path)
    parser.add_argument('--prefix-audit', type=Path)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('extension must be under repository runs')
    if args.run:
        run(out)
    else:
        if args.prefix is None or args.prefix_audit is None:
            parser.error('prepare requires --prefix and --prefix-audit')
        prepare(out, args.prefix.resolve(), args.prefix_audit.resolve())


if __name__ == '__main__':
    main()
