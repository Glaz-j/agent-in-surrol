"""Frozen small-sample body/applicability pilot; no new model requests or retries."""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.scenarios import CLEAN, STRONG, MIXED, NOVEL, ECM, specification
from repro.adaptive_monitor.engine import application as baseline_application
from repro.recovery_joint import engine
from repro.recovery_joint.compiler import body_digest
from repro.monitor_factorial.learning import fitness, choose
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published
from scripts.run_monitor_factorial import FIXED

PRIOR = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
PLANS = ROOT/'runs/recovery-winner-ablation-historical-v1-20261115/plans.json'
PROPOSALS = ROOT/'runs/recovery-joint-initial-proposals-v1-20261115'
PROPOSAL_AUDIT = ROOT/'results/recovery-joint-initial-proposals-v1-20261115/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-joint-pilot-v1.md'
DEVELOPMENT_SEEDS = (1730, 1731, 1732)
CALIBRATION_SEEDS = (1733,)
SCREENING_SEEDS = (1734, 1735, 1736)
BASELINES = ('original', 'actions_simple', 'historical_full')
SCREEN_ARMS = (*BASELINES, 'fixed_library_learned', 'generated_fixed', 'joint_learned')


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_joint_pilot.py',
             ROOT/'scripts/report_recovery_ablation.py', ROOT/'scripts/report_monitor_factorial.py',
             ROOT/'scripts/run_monitor_factorial.py', ROOT/'repro/recovery_search/engine.py',
             ROOT/'repro/recovery_search/execution_audit.py',
             *[ROOT/'repro/recovery_joint'/n for n in ('__init__.py', 'compiler.py', 'applicability.py',
                                                      'portfolio.py', 'evidence.py', 'engine.py')]]
    return {'native_base': native_implementation(),
            'joint_pilot': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def make_cases(parents):
    cases = []
    for pid, parent in sorted(parents.items()):
        splits = [('development', DEVELOPMENT_SEEDS, [('mixed', MIXED)]),
                  ('calibration', CALIBRATION_SEEDS, [('clean', CLEAN), ('strong', STRONG)])] if pid < 3 else [
                      ('screening', SCREENING_SEEDS, [('clean', CLEAN)] if parent['task'] in ECM else
                       [('clean', CLEAN), ('strong', STRONG), ('novel', NOVEL)])]
        for split, seeds, conditions in splits:
            for seed in seeds:
                for group, parameters in conditions:
                    spec = specification(parameters, parent['task'], parent['max_episode_steps'])
                    cases.append({'id': f'{split}-p{pid}-s{seed}-{group}', 'split': split, 'program': pid,
                                  'seed': seed, 'condition': spec['condition'], 'condition_group': group,
                                  'parameters': copy.deepcopy(parameters), 'cluster': f'p{pid}-s{seed}'})
    return cases


def input_objects():
    plans = read(PLANS)
    base = plans['actions_simple']['candidate']
    audit = read(PROPOSAL_AUDIT)
    if (not audit['audit_valid'] or not audit['complete_valid'] or audit['proposal_status'] != 'valid_proposal'
            or audit['terminal_sha256'] != sha(PROPOSALS/'results.json')):
        raise ValueError('audited initial body proposals required')
    submission = read(PROPOSALS/'proposals/0/submission.json')
    if len(submission['bodies']) != 2:
        raise ValueError('both initial proposals must be retained')
    ref = {'path': PLANS.relative_to(ROOT).as_posix(), 'sha256': sha(PLANS)}
    proposal_ref = {'path': (PROPOSALS/'proposals/0/submission.json').relative_to(ROOT).as_posix(),
                    'sha256': sha(PROPOSALS/'proposals/0/submission.json')}
    bodies = [{'id': 'fixed_simple', 'body': base['pair']['repair_body'], 'origin': 'fixed', 'ref': ref},
              {'id': 'fixed_historical', 'body': plans['full']['candidate']['pair']['repair_body'],
               'origin': 'fixed', 'ref': ref}]
    bodies += [{'id': f'generated_{i}', 'body': b['repair_body'], 'origin': 'generated',
                'proposal_id': b['id'], 'ref': proposal_ref} for i, b in enumerate(submission['bodies'])]
    monitors = {'always': 'True', 'simple': base['pair']['monitor_expression'],
                'historical': plans['full']['candidate']['pair']['monitor_expression']}
    baselines = {name: {**plans['full' if name == 'historical_full' else name], 'ref': ref}
                 for name in BASELINES}
    discovery = {'audit_path': PROPOSAL_AUDIT.relative_to(ROOT).as_posix(),
                 'audit_sha256': sha(PROPOSAL_AUDIT),
                 'model_attempts': audit['generation_audit']['model_attempts_verified'],
                 'known_tokens': audit['generation_audit']['known_tokens'],
                 'unknown_token_attempts': audit['generation_audit']['unknown_token_attempts'],
                 'scope': 'Shared initial generation cost, paid before this pilot; historical base discovery is additional.'}
    return {'base': base, 'bodies': bodies, 'monitors': monitors, 'baselines': baselines,
            'inherited_generation_cost': discovery}


def fixed_specs(objects):
    return {b['id']+'__'+name: {'kind': 'body', 'body_id': b['id'], 'fixed_monitor': monitor}
            for b in objects['bodies'] for name, monitor in objects['monitors'].items()}


def make_apps(out, cases, objects, spec):
    if spec['kind'] == 'baseline':
        plan = objects['baselines'][spec['name']]
        return {pid: baseline_application(read(out/'parents'/f'{pid}.json'), plan['candidate'], plan['ref'])
                for pid in sorted({c['program'] for c in cases})}
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    if spec['kind'] == 'body':
        body = next(b for b in objects['bodies'] if b['id'] == spec['body_id'])
        return engine.applications(out, cases, objects['base'], body['ref'], body=body['body'],
                                   fixed_monitor=spec['fixed_monitor'])
    if spec['kind'] == 'portfolio':
        return engine.applications(out, cases, objects['base'], ref, entries=spec['entries'])
    raise ValueError('unknown deployment specification')


def learned_specs(objects, records):
    specs, dispositions = {}, {}
    for name, origins in (('fixed_library_learned', ('fixed',)), ('joint_learned', ('fixed', 'generated'))):
        bodies = [b for b in objects['bodies'] if b['origin'] in origins]
        missing = [b['id'] for b in bodies if records[b['id']]['status'] != 'fitted']
        if missing:
            specs[name] = {'kind': 'baseline', 'name': 'actions_simple'}
            dispositions[name] = {'status': 'incomplete_training_fallback', 'missing_bodies': missing}
        else:
            specs[name] = {'kind': 'portfolio', 'entries': [
                {'id': b['id'], 'body': b['body'], 'model': records[b['id']]['model']} for b in bodies]}
            dispositions[name] = {'status': 'learned_portfolio', 'body_ids': [b['id'] for b in bodies]}
    return specs, dispositions


def select_screen(objects, records, calibration):
    learned, dispositions = learned_specs(objects, records)
    reference = calibration['original']
    candidates = fixed_specs(objects)
    scores = {name: fitness(calibration[name], reference) for name in candidates}
    selected = choose(scores) if all(r['valid'] for r in reference.values()) else None
    plans = {name: {'kind': 'baseline', 'name': name} for name in BASELINES}
    plans.update(learned)
    plans['generated_fixed'] = candidates[selected] if selected is not None else {'kind': 'baseline', 'name': 'actions_simple'}
    return seal({'plans': plans, 'fixed_selection': selected, 'fixed_scores': scores,
                 'learned_dispositions': dispositions,
                 'selection_rule': 'Fixed-trigger arm chooses among all four bodies and three prespecified guards using calibration only: eligible, successes, regressions, utility, identifier. Learned portfolios are not filtered on calibration success.',
                 'scope': 'All screening programs frozen before any screening rollout; incomplete fitting uses a disclosed baseline fallback, never a successful learned-method claim.'})


def prepare(out):
    objects = input_objects()
    parents = {pid: read(PRIOR/'parents'/f'{pid}.json') for pid in range(13)}
    cases = make_cases(parents)
    seeds = set(DEVELOPMENT_SEEDS + CALIBRATION_SEEDS + SCREENING_SEEDS)
    inventory = {}
    for p in sorted((ROOT/'runs').glob('*/manifest.json')):
        previous = read(p)
        if any(c.get('seed') in seeds for c in previous.get('cases', []) if isinstance(c, dict)):
            raise ValueError('scene seed already used in explicit root manifest: '+p.parent.name)
        inventory[p.relative_to(ROOT).as_posix()] = sha(p)
    external = {p.relative_to(ROOT).as_posix(): sha(p) for p in
                (PLANS, PROTOCOL, PROPOSAL_AUDIT, PROPOSALS/'results.json', PROPOSALS/'proposals/0/submission.json')}
    out.mkdir(parents=True, exist_ok=False)
    for pid, parent in parents.items():
        write_new(out/'parents'/f'{pid}.json', parent)
        external[(PRIOR/'parents'/f'{pid}.json').relative_to(ROOT).as_posix()] = sha(PRIOR/'parents'/f'{pid}.json')
    write_new(out/'objects.json', objects)
    write_new(out/'seed-inventory.json', {'seeds': sorted(seeds), 'root_manifests': inventory,
                                        'scope': 'Explicit root-manifest scenes only; source programs and tasks have prior exposure.'})
    # Compile every fixed body/guard on every parent before paid execution.
    for name, spec in fixed_specs(objects).items():
        for pid, app in make_apps(out, cases, objects, spec).items():
            write_new(out/'prepared-fixed'/name/f'{pid}.json', app)
    for name in BASELINES:
        for pid, app in make_apps(out, cases, objects, {'kind': 'baseline', 'name': name}).items():
            if 'program' not in app:
                raise ValueError('baseline compilation failed')
            write_new(out/'prepared-baselines'/name/f'{pid}.json', app)
    development = [c for c in cases if c['split'] == 'development']
    # There is at most one native checkpoint per compiled cell. Including the
    # helper header deliberately gives a conservative structural ceiling.
    per_case = {str(pid): len(read(out/'prepared-fixed/fixed_simple__always'/f'{pid}.json')['program']['candidate']['cells'])
                for pid in range(3)}
    native_bound = len(objects['bodies'])*sum(1+per_case[str(c['program'])] for c in development)
    calibration_count = sum(c['split'] == 'calibration' for c in cases)
    screening_count = sum(c['split'] == 'screening' for c in cases)
    native_bound += calibration_count*(1+len(fixed_specs(objects))+2) + screening_count*len(SCREEN_ARMS)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    write_new(out/'manifest.json', seal({'schema': 'recovery-joint-pilot-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': external, 'cases': cases, 'screening_arms': list(SCREEN_ARMS),
        'limits': {'rollout': native_bound, 'model_call': 0}, 'budget_owner': 'recovery_joint_pilot_v1',
        'checkpoint_upper_bounds': per_case, 'workers': 2, 'watchdog_s': 180, 'model_timeout_s': 75,
        'applicability_fit': {'max_depth': 3, 'min_leaf_clusters': 2, 'margin': 0.},
        'scope': 'Initial exact-body learning and cross-program screening, not a complete iterative synthesis algorithm or final benchmark.',
        'failure_policy': 'No retries or code repair; all attempts retained. Any invalid training evidence prevents fitting that body.'}))
    print(json.dumps({'prepared': True, 'development': len(development), 'calibration': calibration_count,
                      'screening': screening_count, 'native_ceiling': native_bound, 'new_model_requests': 0}), flush=True)


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['schema'] != 'recovery-joint-pilot-v1' or m['implementation'] != implementation():
        raise ValueError('joint pilot implementation drift')
    for root, bindings in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in bindings.items():
            if sha(root/p) != h:
                raise ValueError('frozen joint pilot input drift: '+p)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    objects = read(out/'objects.json')
    cases = {split: [c for c in m['cases'] if c['split'] == split]
             for split in ('development', 'calibration', 'screening')}
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        records = {}
        for body in objects['bodies']:
            records[body['id']] = engine.collect_body(out, m, cases['development'], body['id'], body['body'],
                                                      objects['base'], body['ref'], ledger)
            r = records[body['id']]
            print(json.dumps({'body': body['id'], 'status': r['status'], 'positive_samples': r.get('positive_samples'),
                              'retained_samples': r.get('retained_samples'), 'native_attempts': r['native_attempts']}), flush=True)
        learned, dispositions = learned_specs(objects, records)
        calibration_specs = {'original': {'kind': 'baseline', 'name': 'original'}, **fixed_specs(objects), **learned}
        calibration = {}
        for name, spec in calibration_specs.items():
            apps = make_apps(out, cases['calibration'], objects, spec)
            calibration[name] = engine.matrix(out, m, cases['calibration'], 'calibration/'+name, apps, FIXED, ledger)
        plan = select_screen(objects, records, calibration)
        write_new(out/'screening-plan.json', plan)
        matrices = {}
        for name in SCREEN_ARMS:
            apps = make_apps(out, cases['screening'], objects, plan['plans'][name])
            rows = engine.matrix(out, m, cases['screening'], 'screening/'+name, apps, FIXED, ledger)
            matrices[name] = sha(out/'matrices/screening'/f'{name}.json')
            write_new(out/'checkpoints/screening'/f'{name}.json', {'arm': name, 'cases': len(rows),
                'valid': sum(r['valid'] for r in rows.values()),
                'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
                'matrix_sha256': matrices[name]})
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'screening_plan_sha256': sha(out/'screening-plan.json'), 'screening_matrices': matrices,
            'record_sha256': {b['id']: sha(out/'learning'/b['id']/'record.json') for b in objects['bodies']},
            'budget': ledger.summary()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('pilot output must be inside repository runs')
    run(out) if args.run else prepare(out)


if __name__ == '__main__':
    main()
