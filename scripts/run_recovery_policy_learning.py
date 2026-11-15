"""Fresh-scene 2x2 roll-in/continuation study with fixed and generated libraries."""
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
from repro.recovery_joint.compiler import body_digest
from repro.recovery_continuation.compiler import application as probe_application
from repro.recovery_continuation.evidence import paired_label
from repro.recovery_policy_learning import study
from repro.recovery_policy_learning.model import fit
from scripts.run_monitor_factorial import FIXED, points
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_refined_body_prefix import verify as verify_prefix, seed_inventory
from scripts.run_recovery_continuation_preflight import verify as verify_preflight, implementation as preflight_implementation

PREFIX = ROOT/'runs/recovery-refined-body-prefix-v1-20261115'
PREFLIGHT = ROOT/'runs/recovery-continuation-preflight-v1-20261115'
PROOF = ROOT/'results/recovery-continuation-preflight-v1-20261115/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-policy-learning-v1.md'


def implementation():
    files = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_policy_learning.py',
             *[ROOT/'repro/recovery_policy_learning'/name for name in ('__init__.py', 'model.py', 'compiler.py', 'study.py')]]
    return {'native_and_preflight': preflight_implementation(),
            'policy_learning': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prepare(out):
    prior, preflight = verify_prefix(PREFIX), verify_preflight(PREFLIGHT)
    proof = read(PROOF)
    if (not proof['audit_valid'] or not proof['complete_valid'] or not proof['reference_physical_parity']
            or proof['manifest_sha256'] != preflight['sha256']
            or proof['terminal_sha256'] != sha(PREFLIGHT/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/run_recovery_continuation_preflight.py')):
        raise ValueError('audited native continuation parity required')
    published(PROOF.parent, PROOF.name)
    objects = read(PREFIX/'objects.json')
    if not set(study.BODY_IDS) <= {b['id'] for b in objects['bodies']}:
        raise ValueError('all frozen fixed/refined bodies required')
    parents = {i: read(PREFIX/'parents'/f'{i}.json') for i in range(3)}
    planned = study.cases(parents)
    inventory = seed_inventory(planned)
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    # Compile the two reference policies before claiming any native rollout.
    refs = {policy: {pid: probe_application(parent, objects['base'], ref, candidate_id='pr_reference_'+policy,
                prefix_policy=policy, suffix_policy=policy) for pid, parent in parents.items()}
            for policy in ('none', 'simple')}
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'objects.json', objects)
    write_new(out/'seed-inventory.json', inventory)
    for pid, parent in parents.items():
        write_new(out/'parents'/f'{pid}.json', parent)
    for policy, apps in refs.items():
        for pid, app in apps.items():
            write_new(out/'prepared/references'/policy/f'{pid}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROTOCOL, PROOF, PREFIX/'manifest.json', PREFIX/'objects.json',
                PREFLIGHT/'manifest.json', PREFLIGHT/'results.json', *[PREFIX/'parents'/f'{i}.json' for i in range(3)]]
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-policy-learning-v1', 'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': planned, 'arms': list(study.ARMS), 'modes': study.MODES, 'body_ids': list(study.BODY_IDS),
        'libraries': study.LIBRARIES, 'ref': ref, 'checkpoint_cap': 3,
        'limits': {'rollout': 2*6+4*6*3*(1+6)+12*len(study.ARMS), 'model_call': 0},
        'budget_owner': 'recovery_policy_learning_v1', 'workers': 2, 'watchdog_s': 180, 'model_timeout_s': 75,
        'fit': {'max_depth': 3, 'min_leaf_clusters': 2, 'margin': 0.},
        'scope': 'Six fresh development scenes and twelve fresh development-validation cases on three known source programs. '
                 'Fixed/refined libraries share states, targets, model capacity and ceilings; actual per-library costs differ and are reported. '
                 'No model requests, final-test access, source-transfer claim or automatic ten-seed expansion.'}))
    print(json.dumps({'prepared': True, 'training_scenes': 6, 'gate_cases_per_arm': 12,
                      'gate_arms': len(study.ARMS), 'native_ceiling': 684, 'model_calls': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('policy-learning implementation drift')
    for root, bindings in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in bindings.items():
            if sha(root/rel) != expected:
                raise ValueError('policy-learning input drift: '+rel)
    return m


def probe_apps(out, objects, ref, mode, index, action, selected_cases):
    bodies = {b['id']: b for b in objects['bodies']}
    prefix, suffix = study.MODES[mode]
    return {pid: probe_application(read(out/'parents'/f'{pid}.json'), objects['base'], ref,
                 candidate_id=f'pr_{mode}_{action}_{index}', prefix_policy=prefix, suffix_policy=suffix,
                 checkpoint=index, body=None if action == 'skip' else bodies[action]['body'])
            for pid in sorted({c['program'] for c in selected_cases})}


def collect_mode(out, m, objects, selected_cases, mode, references, plan, ledger):
    bodies = {b['id']: b for b in objects['bodies']}
    probes = {name: [] for name in study.BODY_IDS}
    planned = {(row['case'], p['point']['index']): p for row in plan for p in row['selected']}
    for index, group in study.groups(selected_cases, plan).items():
        apps = {action: probe_apps(out, objects, m['ref'], mode, index, action, group)
                for action in ('skip', *study.BODY_IDS)}
        rows = {action: engine.matrix(out, m, group, f'train/{mode}/point-{index}/{action}', apps[action], FIXED, ledger)
                for action in ('skip', *study.BODY_IDS)}
        for case in group:
            cid, pid = case['id'], case['program']
            control = rows['skip'][cid]
            if control['valid']:
                observed = [p for p in points(out, control) if p['index'] == index]
                if observed != [planned[cid, index]['point']]:
                    raise ValueError('probe roll-in differs from its reference-selected state')
            for name in study.BODY_IDS:
                sample, reason = paired_label(out, case, apps['skip'][pid], apps[name][pid], control, rows[name][cid])
                sample = study.training_sample(mode, sample)
                if sample is not None and sample['repair_invocations_before'] != planned[cid, index]['repair_invocations_before']:
                    raise ValueError('probe recovery budget differs from reference state')
                probes[name].append({'case': cid, 'checkpoint': index, 'control': control, 'probe': rows[name][cid],
                                     'sample': sample, 'excluded_reason': reason})
        print(json.dumps({'training_mode': mode, 'checkpoint': index, 'cases': len(group), 'bodies': len(study.BODY_IDS)}), flush=True)
    records = {}
    for name in study.BODY_IDS:
        directory = out/'learning'/mode/name
        samples = [p['sample'] for p in probes[name] if p['sample'] is not None]
        complete = (all(r['valid'] for r in references.values()) and bool(samples) and len(samples) == len(probes[name])
                    and all(p['control']['valid'] and p['probe']['valid'] for p in probes[name]))
        model = fit(samples, body_digest(bodies[name]['body']), **m['fit']) if complete else None
        record = study.training_record(mode, body_digest(bodies[name]['body']), plan, references, probes[name], samples, model)
        write_new(directory/'probes.json', probes[name])
        write_new(directory/'samples.json', samples)
        write_new(directory/'record.json', record)
        records[name] = record
    return records


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    objects = read(out/'objects.json')
    train = [c for c in m['cases'] if c['phase'] == 'train']
    gate = [c for c in m['cases'] if c['phase'] == 'gate']
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        references, plans = {}, {}
        for policy in ('none', 'simple'):
            apps = {pid: read(out/'prepared/references'/policy/f'{pid}.json') for pid in range(3)}
            references[policy] = engine.matrix(out, m, train, 'references/'+policy, apps, FIXED, ledger)
            plans[policy] = study.point_plan(out, train, references[policy], m['checkpoint_cap'])
        write_new(out/'training-plan.json', seal({'plans': plans, 'reference_hashes': {
            policy: sha(out/'matrices/references'/f'{policy}.json') for policy in references}}))
        records = {}
        for mode, (prefix, suffix) in study.MODES.items():
            records[mode] = collect_mode(out, m, objects, train, mode, references[prefix], plans[prefix], ledger)
        specs = study.libraries(objects, records)
        ref = {'path': (out/'training-plan.json').relative_to(ROOT).as_posix(), 'sha256': sha(out/'training-plan.json')}
        apps = {arm: study.gate_applications(out, gate, objects, specs[arm], ref, arm) for arm in study.ARMS}
        write_new(out/'gate-plan.json', seal({'specs': specs, 'ref': ref,
            'training_records': {mode: {name: sha(out/'learning'/mode/name/'record.json') for name in study.BODY_IDS} for mode in study.MODES},
            'program_sha256': {arm: {str(pid): app['program']['sha256'] for pid, app in group.items()} for arm, group in apps.items()}}))
        for arm in study.ARMS:
            engine.matrix(out, m, gate, 'gate/'+arm, apps[arm], FIXED, ledger)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'training_plan_sha256': sha(out/'training-plan.json'), 'gate_plan_sha256': sha(out/'gate-plan.json'),
            'gate_matrices': {arm: sha(out/'matrices/gate'/f'{arm}.json') for arm in study.ARMS}, 'budget': ledger.summary()})
        print(json.dumps({'status': 'finished', 'native_attempts': ledger.summary()['consumed']['rollout']}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('study must be inside repository runs')
    if args.run:
        run(out)
    else:
        prepare(out)


if __name__ == '__main__':
    main()
