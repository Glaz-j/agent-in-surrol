"""Astra skill-boundary/version factorial; continual orders have a separate protocol."""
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
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.scenarios import CLEAN, STRONG, NOVEL, ECM, specification
from repro.skill_group_reachable.engine import matrix, acquire
from repro.skill_group_reachable.proposal import validate_population
from repro.skill_factorial_reachable.search import generate, search_branch, fixed_plan, calibrate_plan, ATOMIC
from scripts.run_skill_groups_preflight import implementation as group_implementation
from scripts.run_adaptive_monitor_factorial import implementation as execution_implementation
from scripts.run_adaptive_monitor_controls import summarize
from scripts.run_skill_group_continual_v4 import implementation as corrected_implementation, validated_compiler_evidence
from scripts.run_skill_group_factorial_v4 import implementation as prior_implementation

SOURCES = 'runs/repair-transfer-controls-v2-20261112'
PRIOR = 'runs/monitor-factorial-v1-20261112'
BASE_STRUCTURE = {'cut_expression': '0', 'max_statements': 4, 'interface_mode': 'sequence'}
SEED_RESPONSE = 'runs/skill-group-factorial-v2-20261113/search/bootstrap/round0/proposal/response.body'
ARMS = ('original', 'seed_fixed', 'A', 'B', 'stack', 'joint', 'atomic', 'fixed')


COVERAGE = 'runs/skill-probe-coverage-v1-20261113'
COVERAGE_AUDIT = 'results/skill-probe-coverage-v1-20261113/final-audit.json'


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/skill_factorial_reachable').glob('*.py'))]
    return {'prior': prior_implementation(), 'corrected_learning': corrected_implementation(),
            'factorial_v5': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def schedule_bound(seed_versions=2):
    def acquisition(versions, fit):
        return 12*(1 + 2*versions + versions + int(fit))
    pieces = {'original_development': 12, 'seed_and_atomic': 2*acquisition(seed_versions, True),
        'A_search': 4*acquisition(4, False), 'joint_and_structure_controls': 12*acquisition(4, True),
        'calibration': 12+5*4*12, 'evaluation': 8*220}
    return {'components': pieces, 'native_executions': sum(pieces.values()), 'model_requests': 8}


def prepare(out):
    parents, external, cases = {}, validated_compiler_evidence(), []
    prior_manifest = 'runs/skill-group-factorial-v4-20261113/manifest.json'
    external[prior_manifest] = sha(ROOT/prior_manifest)
    diagnostic = read(ROOT/COVERAGE_AUDIT)
    if not diagnostic['audit_valid'] or diagnostic['execution']['invalid_executions']:
        raise ValueError('valid complete acquisition diagnostic required')
    if diagnostic['results_sha256'] != sha(ROOT/COVERAGE/'results.json'):
        raise ValueError('diagnostic result drift')
    if diagnostic['auditor_sha256'] != sha(ROOT/'scripts/report_skill_probe_coverage.py'):
        raise ValueError('diagnostic auditor drift')
    for path in (COVERAGE_AUDIT, COVERAGE+'/manifest.json', COVERAGE+'/results.json'):
        external[path] = sha(ROOT/path)
    for i in range(13):
        path = ROOT/(PRIOR if i < 3 else SOURCES)/'parents'/f'{i}.json'
        parents[i] = read(path)
        external[path.relative_to(ROOT).as_posix()] = sha(path)
        schedules = [('development', (1350, 1351), (('clean', CLEAN), ('strong', STRONG))),
                     ('calibration', (1352, 1353), (('clean', CLEAN), ('strong', STRONG)))] if i < 3 else [
                     ('evaluation', tuple(range(1360, 1370)), (('clean', CLEAN),) if parents[i]['task'] in ECM else
                      (('clean', CLEAN), ('strong', STRONG), ('novel', NOVEL)))]
        for split, seeds, conditions in schedules:
            for seed in seeds:
                for condition, parameters in conditions:
                    spec = specification(parameters, parents[i]['task'], parents[i]['max_episode_steps'])
                    cases.append({'id': f'{split}-p{i}-s{seed}-{condition}', 'split': split, 'program': i,
                        'seed': seed, 'condition': spec['condition'], 'condition_group': condition,
                        'parameters': parameters, 'cluster': f'p{i}-s{seed}'})
    preflight = ROOT/'results/skill-groups-preflight-v1-20261113/final-audit.json'
    checked = read(preflight)
    if not checked.get('complete_parity') or not checked['audit_valid'] or checked['invalid_executions']:
        raise ValueError('complete valid inline-group preflight required')
    external[preflight.relative_to(ROOT).as_posix()] = sha(preflight)
    rejected = ROOT/'results/skill-group-factorial-v1-20261113/terminal-audit.json'
    prior = read(rejected)
    if not prior['audit_valid'] or prior['factorial_complete']:
        raise ValueError('audited initial-proposal rejection required')
    external[rejected.relative_to(ROOT).as_posix()] = sha(rejected)
    second_rejected = ROOT/'results/skill-group-factorial-v2-20261113/terminal-audit.json'
    second = read(second_rejected)
    if not second['audit_valid'] or second['factorial_complete']:
        raise ValueError('audited second bootstrap rejection required')
    external[second_rejected.relative_to(ROOT).as_posix()] = sha(second_rejected)
    raw = read(ROOT/SEED_RESPONSE)
    population = json.loads(raw['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
    validate_population(population, {i: parents[i] for i in range(3)})
    external[SEED_RESPONSE] = sha(ROOT/SEED_RESPONSE)
    seed = population['candidates'][0]
    if read(ROOT/COVERAGE/'seed-candidate.json')['candidate'] != seed:
        raise ValueError('diagnostic and factorial initial candidate differ')
    if read(ROOT/COVERAGE/'manifest.json')['cases'] != [c for c in cases if c['split'] == 'development']:
        raise ValueError('diagnostic development cases differ')
    if schedule_bound(len(seed['versions']))['native_executions'] > 5000:
        raise ValueError('enumerated schedule exceeds native ceiling')
    external[COVERAGE+'/seed-candidate.json'] = sha(ROOT/COVERAGE/'seed-candidate.json')
    seed_ref = {'kind': 'shared_historical_candidate_after_development_diagnostic', 'path': SEED_RESPONSE,
                'sha256': sha(ROOT/SEED_RESPONSE), 'candidate_index': 0}
    context = ROOT/PRIOR/'training-context.json'
    external[context.relative_to(ROOT).as_posix()] = sha(context)
    out.mkdir(parents=True, exist_ok=False)
    for i, parent in parents.items(): write_new(out/'parents'/f'{i}.json', parent)
    write_new(out/'seed-candidate.json', {'candidate': seed, 'ref': seed_ref})
    write_new(out/'training-context.json', {'api_reference': read(context)['api_reference'],
        'source_programs': [[c['code'] for c in python_cells(parents[i]['responses'])] for i in range(3)],
        'objective': 'Independent native success and regressions, then runtime cost, verified reuse/locality, description length and full validation cost.',
        'native_horizon': 50, 'initial_structure': BASE_STRUCTURE})
    m = seal({'schema': 'skill-group-factorial-v5', 'implementation': implementation(), 'external_inputs': external,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))},
        'cases': cases, 'arms': list(ARMS), 'rounds': 2, 'candidates_per_round': 2,
        'checkpoint_cap_per_case': 2, 'thresholds': [-.03, 0., .03], 'workers': 2,
        'watchdog_s': 150, 'model_timeout_s': 75, 'proposal_timeout_s': 300,
        'limits': {'rollout': 5000, 'model_call': 8}, 'budget_owner': 'skill_group_factorial_v5',
        'enumerated_schedule': schedule_bound(len(seed['versions'])),
        'historical_acquisition_diagnostic': {'study': COVERAGE, 'audit': COVERAGE_AUDIT,
            'native_attempts': diagnostic['execution']['physical_attempts_verified'],
            'model_requests': diagnostic['execution']['model_attempts_verified']},
        'historical_rejected_attempts': [{'audit': rejected.relative_to(ROOT).as_posix(), 'native_attempts': 12, 'model_requests': 1, 'tokens': 22722}, {'audit': second_rejected.relative_to(ROOT).as_posix(), 'native_attempts': 12, 'model_requests': 1, 'tokens': 20965}],
        'notes': [
            'V5 repairs native compilation and proposal-interface defects while preserving all eight arms, budgets, seed candidates, scene banks and guard-feasible acquisition. It uses audited reachability-aware compilation and the consistent fixed-structure contract already used by continual V4. Request candidate IDs have lowercase branch/round prefixes, including a_r0_ for the A arm; these IDs are provenance only.',
            'The compiler prerequisite has 90 audited native executions with zero model requests; this historical validation and prior study costs are retained. No V4 searched candidate, routing model, calibration or evaluation outcome trains V5. New model proposals mean this rerun is not a paired causal estimate of the correction effect.',
            'V1 stopped at an invalid bootstrap submission: generic method branches confused the native return-type checker. V2 specializes known API methods and retains the original checker; V1 costs remain historical and are not erased.',
            'Reuse the same historical first V2 Astra candidate already evaluated in V3 development and the acquisition diagnostic. This is disclosed outcome-informed method development, not a fresh untested initialization. No new bootstrap request or relabeling of the original V2 rejection occurs.',
            'Retain V4 acquisition under the corrected compiler: per version, exclude structurally provably false method/group guards and select up to two temporally separated possible sites. Unknown arguments, memory and observations remain eligible. Actual body use and complete effects are measured, not inferred from guards.',
            'Initial candidate runs full native trials and competence fitting. B learns conditional routing without changing its structure or bodies; A searches structure/bodies and selects one fixed version.',
            'A receives fixed-version evidence only. Joint receives actual learned-policy outcomes, fitted competence and paired interventions when proposing the next generation.',
            'Stack fits the selected A intervention samples only after A selection. B, stack, joint and both structural controls calibrate independently on the same separate scenes.',
            'Atomic and fixed-structure controls each get two rounds of two candidates and their own actual probes and model outcomes, rather than inheriting bodies optimized only for joint.',
            'The atomic initial candidate reuses common version bodies under atomic boundaries and pays for fresh competence evidence; no samples transfer across structures.',
            'Every probe changes one group only, checks the entire pre-intervention action prefix and observes the complete native continuation. Trials are rerun from initial state, not restored Python snapshots.',
            'Selection retains original fallback. Calibration rejects observed regressions against original; this is an empirical screen, not a safety guarantee.',
            'Evaluation has ten tasks x ten clean scenes, six PSM x ten strong and six PSM x ten novel scenes, 220 per arm. All eight deployment plans freeze before any evaluation outcome.',
            'Development and evaluation use different source programs. Training has three PSM task families; new PSM families test transfer. ECM uses explicit original fallback because no ECM version is trained.',
            'Versions route on public group-entry features, arguments and local memory, never task names, seeds or group fingerprints. Static interface reuse alone is not evidence of successful transfer.',
            'Worst-case enumerated schedule with the two-version seed: 4856 native attempts and 8 new model calls, within a 5000-execution hard cap and with no automatic retry; rejected proposals and runtime failures retain their costs.',
            'All original, fixed and learned native/model costs are reported with their provenance. Existing source generation and initial representation tests are historical, not claimed free research.',
            'All eight arms use the revised acquisition rule where interventions are needed; atomic/fixed controls receive independent searches. Fresh development and calibration trials are paid. No original V3 search candidate, learned value model, calibration outcome or evaluation outcome initializes this study. Evaluation plans freeze before any V5 evaluation; the shared scene bank is paired research evidence, not an independent new benchmark.',
            'This protocol addresses factorial and held-out transfer. Sequential task orders, single-version replacement and old-task regression banks remain a separate required experiment before scheme three is complete.']})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'limits': m['limits'],
                      'cases': {s: sum(c['split'] == s for c in cases) for s in ('development', 'calibration', 'evaluation')}}), flush=True)


def dispatch(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for path, expected in m['inputs'].items():
        if sha(out/path) != expected: raise ValueError('frozen input drift')
    for path, expected in m['external_inputs'].items():
        if sha(ROOT/path) != expected: raise ValueError('historical evidence drift')
    published = subprocess.check_output(['git', 'show', 'origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()], cwd=ROOT)
    if json.loads(published) != m: raise ValueError('publish protocol before execution')
    key = Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    splits = {s: [c for c in m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'evaluation')}
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original, _ = matrix(out, m, splits['development'], 'development/original', None, None, ledger, None)
        initial = read(out/'seed-candidate.json')
        ref = initial['ref']
        seed = acquire(out, m, splits['development'], 'seed', initial['candidate'], ledger, ref, original, fit=True)
        if seed['status'] != 'valid_candidate' or seed['best_fixed_version'] is None:
            write_new(out/'results.json', {'status': 'initial_candidate_invalid', 'manifest_sha256': m['sha256'], 'budget': ledger.summary()})
            return
        atomic_candidate = copy.deepcopy(seed['candidate'])
        atomic_candidate.update(id='atomic_initial', parents=[], structure=ATOMIC,
            rationale='Predeclared atomic-boundary ablation with identical common version bodies and fresh physical evidence.')
        atomic_ref = {'kind': 'atomic_structure_ablation', 'source': ref, 'source_candidate': seed['candidate']['id']}
        atomic_seed = acquire(out, m, splits['development'], 'atomic_seed', atomic_candidate, ledger, atomic_ref, original, fit=True)
        selected = {}
        for branch, fixed_structure, initial in (('A', None, seed), ('joint', None, seed),
                                                 ('atomic', ATOMIC, atomic_seed), ('fixed', BASE_STRUCTURE, seed)):
            selected[branch] = search_branch(out, m, splits['development'], original, initial,
                branch=branch, fixed_structure=fixed_structure, ledger=ledger, api_key=key)
        calibration, _ = matrix(out, m, splits['calibration'], 'calibration/original', None, None, ledger, None)
        plans = {'original': fixed_plan(None), 'seed_fixed': fixed_plan(seed), 'A': fixed_plan(selected['A'])}
        for name, record in (('B', seed), ('stack', selected['A']), ('joint', selected['joint']),
                             ('atomic', selected['atomic']), ('fixed', selected['fixed'])):
            plans[name] = calibrate_plan(out, m, splits['calibration'], calibration, record, name=name,
                                         ledger=ledger, refit=name == 'stack')
        write_new(out/'evaluation-plan.json', seal({'plans': plans, 'budget_before_evaluation': ledger.summary()}))
        evaluation = {}
        for name in ARMS:
            plan = plans[name]
            rows, _ = matrix(out, m, splits['evaluation'], 'evaluation/'+name, plan['candidate'], plan['policy'], ledger, plan['ref'])
            evaluation[name] = summarize(rows, splits['evaluation'])
        write_new(out/'results.json', {'schema': 'skill-group-factorial-results-v1', 'status': 'finished',
            'manifest_sha256': m['sha256'], 'scores': evaluation, 'budget': ledger.summary(),
            'evaluation_plan_sha256': sha(out/'evaluation-plan.json')})
        print(json.dumps({'status': 'finished', 'scores': evaluation}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if args.prepare == args.run: parser.error('exactly one of --prepare or --run')
    (prepare if args.prepare else dispatch)(args.out.resolve())


if __name__ == '__main__': main()
