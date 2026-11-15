"""Three independent generation searches with explicit feedback/cost controls."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.analysis import python_cells
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose
from repro.paired.suite import suite_lock
from repro.counterexample_search.domain import pool
from repro.adaptive_monitor.scenarios import CLEAN, STRONG, MIXED, NOVEL, ECM, specification
from repro.recovery_search.engine import matrix, acquire, application, physical_parity, NO_CUT
from repro.adaptive_monitor.proposal import TOOL, validate_population
from repro.adaptive_monitor.evidence import risk_summary
from repro.monitor_factorial.learning import fitness
from repro.recovery_discovery.ablation import variants
from repro.recovery_search.search_design import discovery_design, RESAMPLING_ARM
from repro.recovery_search.feedback_controls import MODES, plan_request, proposal_ids, ProposalViewTooLarge
from scripts.run_monitor_factorial import NONE, FIXED, NOOP
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation, selection
from scripts.run_recovery_fixed_pool import gate_record as historical_gate, published

PRIOR = 'runs/adaptive-monitor-factorial-v1-20261112'
HISTORICAL_AUDIT = 'results/recovery-winner-ablation-historical-v1-20261115/final-audit.json'
BANK_AUDIT = 'results/recovery-fixed-pool-v1-20261115/final-audit.json'
DEVELOPMENT_SEED = 1710
SCREENING_SEEDS = (1711, 1712, 1713)
SEARCH_RANDOM_SEEDS = (28101, 28102, 28103)
REPETITIONS = 3


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_independent_search.py',
             ROOT/'scripts/report_adaptive_monitor_factorial.py', ROOT/'scripts/report_monitor_factorial.py',
             ROOT/'repro/recovery_discovery/ablation.py',
             *[ROOT/'repro/recovery_search'/name for name in
               ('__init__.py', 'feedback_controls.py', 'search_design.py', 'search_execution_audit.py', 'engine.py')]]
    return {'native_base': native_implementation(),
            'search_files': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def unit_name(repetition, arm):
    if type(repetition) is not int or repetition not in range(REPETITIONS) or arm not in MODES:
        raise ValueError('unknown search unit')
    return f'r{repetition}/{arm}'


def make_cases(parents):
    cases = []
    for pid, parent in sorted(parents.items()):
        development = pid < 3
        split = 'development' if development else 'screening'
        conditions = ((('clean', CLEAN), ('strong', STRONG), ('mixed', MIXED)) if development else
                      (('clean', CLEAN),) if parent['task'] in ECM else
                      (('clean', CLEAN), ('strong', STRONG), ('novel', NOVEL)))
        for seed in (DEVELOPMENT_SEED,) if development else SCREENING_SEEDS:
            for group, parameters in conditions:
                spec = specification(parameters, parent['task'], parent['max_episode_steps'])
                cases.append({'id': f'{split}-p{pid}-s{seed}-{group}', 'split': split, 'program': pid,
                    'seed': seed, 'condition': spec['condition'], 'condition_group': group,
                    'parameters': copy.deepcopy(parameters), 'cluster': f'p{pid}-s{seed}'})
    return cases


def baseline_plans(seed, seed_ref, winner, winner_ref):
    plans = {'original': {'candidate': None, 'policy': None, 'ref': None},
             'seed_fixed': {'candidate': seed, 'policy': FIXED, 'ref': seed_ref},
             'historical_full': {'candidate': winner, 'policy': FIXED, 'ref': winner_ref}}
    edits = variants(winner)
    for arm in ('actions_only', 'actions_simple'):
        plans[arm] = {**edits[arm], 'ref': winner_ref}
    return copy.deepcopy(plans)


def budget_specs(design, screening_cases, baseline_count):
    specs = {'shared': {'owner': 'recovery_search_shared_v1',
                        'limits': design['resources']['shared_initialization_max']}}
    for rep in range(REPETITIONS):
        for arm in MODES:
            specs[unit_name(rep, arm)] = {'owner': f'recovery_search_r{rep}_{arm}_v1',
                                        'limits': design['resources']['per_search_limits']}
    specs['screening'] = {'owner': 'recovery_search_screening_v1',
        'limits': {'rollout': screening_cases*(REPETITIONS*len(MODES)+baseline_count), 'model_call': 0}}
    return copy.deepcopy(specs)


def prepare(out):
    prior = ROOT/PRIOR
    out.mkdir(parents=True, exist_ok=False)
    external, parents = {}, {}
    for pid in range(13):
        p = prior/'parents'/f'{pid}.json'
        parents[pid] = read(p)
        write_new(out/'parents'/f'{pid}.json', parents[pid])
        external[p.relative_to(ROOT).as_posix()] = sha(p)
        if pid < 3:
            write_new(out/'pools'/f'{pid}.json', pool(parents[pid]['task'], parents[pid]['max_episode_steps']))
    cases = make_cases(parents)
    seed_path, winner_path = prior/'seed-candidate.json', prior/'evaluation-plan.json'
    context_path = prior/'training-context.json'
    for p in (seed_path, winner_path, context_path, ROOT/'docs/recovery-independent-search-protocol-v1.md'):
        external[p.relative_to(ROOT).as_posix()] = sha(p)
    seed = read(seed_path)
    winner = read(winner_path)['random_search']['candidate']
    seed_ref = {'path': seed_path.relative_to(ROOT).as_posix(), 'sha256': sha(seed_path)}
    winner_ref = {'path': winner_path.relative_to(ROOT).as_posix(), 'sha256': sha(winner_path)}
    plans = baseline_plans(seed, seed_ref, winner, winner_ref)
    write_new(out/'seed-candidate.json', seed)
    write_new(out/'baselines.json', plans)
    write_new(out/'training-context.json', {'api_reference': read(context_path)['api_reference'],
        'source_programs': [[c['code'] for c in python_cells(parents[i]['responses'])] for i in range(3)],
        'native_horizon': 50, 'shared_historical_candidate': seed,
        'objective': read(context_path)['objective']})
    for name, plan in plans.items():
        for pid in range(13):
            app = application(parents[pid], plan['candidate'], plan['ref'])
            if 'program' not in app: raise ValueError(f'baseline compilation failed: {name}/{pid}')
            write_new(out/'prepared-baselines'/name/f'{pid}.json', app)
    inventory = {}
    seeds = {DEVELOPMENT_SEED, *SCREENING_SEEDS}
    for path in sorted((ROOT/'runs').glob('*/manifest.json')):
        previous = read(path)
        if any(c.get('seed') in seeds for c in previous.get('cases', []) if isinstance(c, dict)):
            raise ValueError('scene seed already present in root manifest: '+path.parent.name)
        inventory[path.relative_to(ROOT).as_posix()] = sha(path)
    write_new(out/'seed-inventory.json', {'seeds': sorted(seeds), 'root_manifests': inventory,
        'scope': 'explicit root-manifest seeds only; historical task/program exposure remains'})
    design = discovery_design(REPETITIONS)
    write_new(out/'discovery-design.json', design)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    specs = budget_specs(design, sum(c['split'] == 'screening' for c in cases), len(plans))
    manifest = seal({'schema': 'recovery-independent-search-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': external, 'cases': cases, 'repetitions': REPETITIONS,
        'arms': list(MODES), 'schedule': design['schedule'], 'budget_specs': specs,
        'development_seed': DEVELOPMENT_SEED, 'search_random_seeds': list(SEARCH_RANDOM_SEEDS),
        'random_seed': SEARCH_RANDOM_SEEDS[0], 'checkpoint_cap_per_case': 2, 'acquisition_rounds': 3,
        'workers': 2, 'watchdog_s': 180, 'model_timeout_s': 75, 'proposal_timeout_s': 300,
        'prior_ref': seed_ref, 'historical_gate_audit': HISTORICAL_AUDIT, 'bank_gate_audit': BANK_AUDIT,
        'screening_baselines': list(plans),
        'scope': 'three fresh generation searches per arm; whole-packet mismatch depends on donor searches; screening is not the final benchmark',
        'failure_policy': 'failed attempts remain charged, retain every repetition, no automatic retries',
        'expansion_policy': 'separate admission required after screening; retain these three searches when extending to ten'})
    write_new(out/'manifest.json', manifest)
    print(json.dumps({'prepared': True, 'manifest_sha256': manifest['sha256'],
        'development_cases': sum(c['split'] == 'development' for c in cases),
        'screening_cases': sum(c['split'] == 'screening' for c in cases),
        'limits': {k: sum(s['limits'][k] for s in specs.values()) for k in ('rollout', 'model_call')}}), flush=True)


def verify_inputs(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['schema'] != 'recovery-independent-search-v1' or m['implementation'] != implementation():
        raise ValueError('search implementation differs')
    for p, h in m['inputs'].items():
        if sha(out/p) != h: raise ValueError('frozen search input differs: '+p)
    for p, h in m['external_inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('historical search input differs: '+p)
    return m


def gate_record(m):
    historical = historical_gate(m)
    path = ROOT/m['bank_gate_audit']
    bank = read(path)
    if bank.get('schema') != 'recovery-fixed-pool-audit-v1' or not bank.get('audit_valid') or not bank.get('complete_valid'):
        raise ValueError('complete valid fixed-pool diagnostic required')
    return {'schema': 'recovery-independent-search-admission-v1', 'manifest_sha256': m['sha256'],
            'historical_gate': historical, 'bank_audit_path': m['bank_gate_audit'],
            'bank_audit_sha256': sha(path), 'bank_manifest_sha256': bank['manifest_sha256']}


def execution_config(manifest, name, repetition=None):
    spec = manifest['budget_specs'][name]
    return {**manifest, 'budget_owner': spec['owner'], 'limits': spec['limits'],
            'random_seed': manifest['search_random_seeds'][0 if repetition is None else repetition]}


def resample_candidate(out, m, dev, pid, candidate, ref, ledger, original):
    base = 'development/'+pid
    control = matrix(out, m, dev, base+'/none', candidate, NONE, ledger, ref)
    unsplit = matrix(out, m, dev, base+'/unsplit', {**candidate, 'layout': NO_CUT}, NONE, ledger, ref)
    parity = physical_parity(out, control, unsplit)
    write_new(out/'learning'/pid/'parity.json', {'valid': parity})
    record = {'status': 'invalid_layout_parity', 'candidate': candidate, 'pid': pid, 'ref': ref}
    if parity:
        fixed = matrix(out, m, dev, base+'/fixed', candidate, FIXED, ledger, ref)
        record.update(status='valid_candidate', none=control, fixed=fixed,
                      fixed_score=fitness(fixed, original), fixed_risk=risk_summary(out, fixed))
    write_new(out/'learning'/pid/'record.json', record)
    return record


def feedback_record_paths(out, step):
    arm, rnd = step['arm'], step['round']
    if arm in ('no_feedback', 'static_guidance', RESAMPLING_ARM): return None
    if rnd == 0: return ['learning/seed/record.json']
    donor_arm = 'matched_active' if arm == 'matched_active' else 'matched_random'
    unit = unit_name(step['feedback_repetition'], donor_arm)
    completed = read(out/'search'/unit/f'round{rnd-1}'/'completed.json')
    if completed['status'] != 'finished': raise ValueError('feedback round not complete')
    return completed['record_paths']


def run(out):
    m = verify_inputs(out)
    if read(out/'admission.json') != gate_record(m): raise ValueError('search admission differs')
    published(out, 'manifest.json')
    published(out, 'admission.json')
    seed, training = read(out/'seed-candidate.json'), read(out/'training-context.json')
    dev = [c for c in m['cases'] if c['split'] == 'development']
    screening = [c for c in m['cases'] if c['split'] == 'screening']
    key = Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    with suite_lock(out):
        ledgers = {name: BudgetLedger(out/'budgets'/name, spec['limits'], owner=spec['owner'], create=True)
                   for name, spec in m['budget_specs'].items()}
        common_m, ledger = execution_config(m, 'shared'), ledgers['shared']
        original = matrix(out, common_m, dev, 'parity/original', None, None, ledger, None)
        maximal = matrix(out, common_m, dev, 'parity/maximal', {'pair': NOOP, 'layout': {
            'priority_expression': 'move + grip + observe + both', 'max_new_boundaries': 12}},
            NONE, ledger, {'kind': 'maximal_layout_parity'})
        if not physical_parity(out, original, maximal): raise RuntimeError('native maximal-layout parity failed')
        write_new(out/'parity.json', {'valid': True, 'episodes': 18})
        original_risk = risk_summary(out, original)
        common = acquire(out, common_m, dev, 'seed', seed, m['prior_ref'], ledger, original, branch='seed')
        records = {unit_name(rep, arm): {'seed': common} for rep in range(REPETITIONS) for arm in MODES}
        submissions = {name: [] for name in records}
        for step in m['schedule']:
            rep, arm, rnd = step['repetition'], step['arm'], step['round']
            unit = unit_name(rep, arm)
            config, ledger = execution_config(m, unit, rep), ledgers[unit]
            base = out/'search'/unit/f'round{rnd}'
            paths = feedback_record_paths(out, step)
            try:
                planned = plan_request(training, seed, submissions[unit], mode=arm,
                    proposal_round=rnd, repetition=rep, repetitions=REPETITIONS,
                    evidence_root=out if paths is not None else None, record_paths=paths)
            except ProposalViewTooLarge:
                write_new(base/'planning-failure.json', {'error_type': 'ProposalViewTooLarge', 'model_attempts': 0})
                write_new(base/'completed.json', {'status': 'finished', 'proposal_status': 'planning_error', 'record_paths': []})
                continue
            for filename, value in [('view.json', planned['view']), ('host.json', planned['host']),
                                    ('sizing.json', planned['sizing_attempts'])]:
                write_new(base/filename, value)
            if planned['packet'] is not None: write_new(base/'feedback-packet.json', planned['packet'])
            with (base/'request.planned.json').open('xb') as f: f.write(planned['request'])
            used = proposal_ids(seed, submissions[unit], rnd)
            result = propose(planned['request'], TOOL, base/'proposal', ledger,
                             lambda value: validate_population(value, used_ids=used),
                             api_key=key, timeout_s=m['proposal_timeout_s'])
            generated_paths = []
            if result['status'] == 'valid_proposal':
                value = read(base/'proposal/submission.json')
                submissions[unit].append({'round': rnd, 'submission': value})
                ref = {'path': (base/'proposal/submission.json').relative_to(ROOT).as_posix(),
                       'sha256': sha(base/'proposal/submission.json')}
                for candidate in value['candidates']:
                    pid = unit+'/'+candidate['pair']['id']
                    if arm == RESAMPLING_ARM:
                        record = resample_candidate(out, config, dev, pid, candidate, ref, ledger, original)
                    else:
                        record = acquire(out, config, dev, pid, candidate, ref, ledger, original,
                                         branch='A' if arm == 'matched_active' else 'random_search')
                    records[unit][candidate['pair']['id']] = record
                    generated_paths.append(f'learning/{pid}/record.json')
            write_new(base/'completed.json', {'status': 'finished', 'proposal_status': result['status'],
                                             'record_paths': generated_paths})
            print(json.dumps({'unit': unit, 'round': rnd, 'proposal_status': result['status'],
                              'evaluated_candidates': len(generated_paths)}), flush=True)
        plans = read(out/'baselines.json')
        for unit, candidates in records.items():
            chosen = selection(out, unit, candidates, original, original_risk)
            plans[unit] = {'candidate': chosen['candidate'], 'ref': chosen['ref'],
                           'policy': FIXED if chosen['candidate'] is not None else None}
        # This immutable file contains every winner before any screening run.
        write_new(out/'screening-plan.json', seal({'manifest_sha256': m['sha256'], 'plans': plans,
            'selection_sha256': {unit: sha(out/'search'/unit/'selection.json') for unit in records}}))
        config, ledger = execution_config(m, 'screening'), ledgers['screening']
        hashes = {}
        for name, plan in plans.items():
            rows = matrix(out, config, screening, 'screening/'+name, plan['candidate'], plan['policy'], ledger, plan['ref'])
            hashes[name] = sha(out/'matrices/screening'/(name+'.json'))
            write_new(out/'checkpoints/screening'/(name+'.json'), {'name': name, 'cases': len(rows),
                'valid': sum(r['valid'] for r in rows.values()),
                'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
                'matrix_sha256': hashes[name]})
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'admission_sha256': sha(out/'admission.json'), 'screening_plan_sha256': sha(out/'screening-plan.json'),
            'matrix_sha256': hashes, 'budgets': {name: ledger.summary() for name, ledger in ledgers.items()}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--run', action='store_true')
    group.add_argument('--admit', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('search must be inside repository runs')
    if args.run: run(out)
    elif args.admit: write_new(out/'admission.json', gate_record(verify_inputs(out)))
    else: prepare(out)


if __name__ == '__main__': main()
