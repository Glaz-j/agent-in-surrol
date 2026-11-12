"""Three task-batch orders, retained-version controls, and sealed checkpoint tests."""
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
from repro.skill_group_continual.budget import ContinualBudget
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.scenarios import CLEAN, STRONG, ECM, specification
from repro.skill_group_reachable.engine import matrix
from repro.skill_group_reachable.continual import BRANCHES, ORDERS, ORIGINAL, prefix, update
from scripts.run_skill_probe_coverage import implementation as coverage_implementation
from scripts.run_skill_group_continual_v3 import implementation as prior_implementation
from scripts.run_skill_reachability_preflight import implementation as compiler_implementation
from scripts.run_adaptive_monitor_controls import summarize


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/skill_group_reachable').glob('*.py')),
             *sorted((ROOT/'repro/skill_group_contracts').glob('*.py'))]
    return {'prior': prior_implementation(), 'coverage': coverage_implementation(), 'compiler_validation': compiler_implementation(), 'continual_v4': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def validated_compiler_evidence():
    audit_path = ROOT/'results/skill-reachability-preflight-v1-20261113/final-audit.json'
    run = ROOT/'runs/skill-reachability-preflight-v1-20261113'
    audit = read(audit_path)
    manifest = verify_seal(read(run/'manifest.json'))
    report = read(run/'results.json')
    if not (audit.get('audit_valid') and audit.get('complete_parity') and
            audit.get('physical_attempts') == 90 and audit.get('invalid_executions') == 0 and
            audit.get('model_attempts') == 0 and report.get('valid_programs') == 30 and
            report.get('status') == 'finished'):
        raise ValueError('complete valid compiler execution audit required')
    if (audit['manifest_sha256'] != manifest['sha256'] or audit['results_sha256'] != sha(run/'results.json')
            or manifest['implementation'] != compiler_implementation()):
        raise ValueError('compiler validation provenance drift')
    for field, filename in (('auditor_sha256', 'report_skill_reachability_preflight.py'),
                            ('native_auditor_sha256', 'report_diagnosis_operator_factorial.py'),
                            ('evidence_auditor_sha256', 'report_skill_roles_preflight.py')):
        if audit[field] != sha(ROOT/'scripts'/filename): raise ValueError('compiler auditor drift')
    paths = [audit_path, run/'manifest.json', run/'results.json',
             ROOT/'results/skill-group-continual-v3-20261113/reachability-static-replay-001.json',
             ROOT/'results/skill-group-continual-v3-20261113/reachability-population-diagnostic-001.json']
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}


def case(parent, program, seed, split, condition, *, order=None, stage=None):
    parameters = CLEAN if condition == 'clean' else STRONG
    physical = specification(parameters, parent['task'], parent['max_episode_steps'])
    name = split if order is None else f'{split}-o{order}-t{stage}'
    value = {'id': f'{name}-p{program}-s{seed}-{condition}', 'split': split, 'program': program, 'seed': seed,
             'condition': physical['condition'], 'condition_group': condition, 'parameters': parameters,
             'cluster': f'p{program}-s{seed}'}
    if order is not None: value.update(order=order, stage=stage)
    return value


def prepare(out):
    parents, cases = {}, []
    external = validated_compiler_evidence()
    for i in range(3, 13):
        path = ROOT/'runs/repair-transfer-controls-v2-20261112/parents'/f'{i}.json'
        parents[i] = read(path)
        external[path.relative_to(ROOT).as_posix()] = sha(path)
        if parents[i]['task'] not in ECM:
            cases.extend(case(parents[i], i, seed, 'development', condition)
                         for seed, condition in ((1370, 'clean'), (1371, 'strong')))
        for seed in range(1390, 1400):
            for condition in ('clean',) if parents[i]['task'] in ECM else ('clean', 'strong'):
                cases.append(case(parents[i], i, seed, 'evaluation', condition))
    for order_index, order in enumerate(ORDERS):
        if sorted(i for batch in order for i in batch) != list(range(3, 9)):
            raise ValueError('six manipulation families required exactly once per order')
        for stage in range(3):
            for i in prefix(order, stage):
                for offset, condition in enumerate(('clean', 'strong')):
                    seed = 1420+order_index*10+stage*2+offset
                    cases.append(case(parents[i], i, seed, 'calibration', condition, order=order_index, stage=stage))
    prior = ROOT/'runs/skill-group-continual-v3-20261113/manifest.json'
    external[prior.relative_to(ROOT).as_posix()] = sha(prior)
    acquisition = ROOT/'runs/skill-probe-coverage-v1-20261113/manifest.json'
    external[acquisition.relative_to(ROOT).as_posix()] = sha(acquisition)
    api = ROOT/'runs/monitor-factorial-v1-20261112/training-context.json'
    external[api.relative_to(ROOT).as_posix()] = sha(api)
    out.mkdir(parents=True, exist_ok=False)
    for i, parent in parents.items(): write_new(out/'parents'/f'{i}.json', parent)
    write_new(out/'api-reference.json', read(api)['api_reference'])
    m = seal({'schema': 'skill-group-continual-v4', 'implementation': implementation(), 'external_inputs': external,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))},
        'cases': cases, 'orders': [[list(batch) for batch in order] for order in ORDERS], 'branches': list(BRANCHES),
        'checkpoint_cap_per_case': 2, 'workers': 2, 'watchdog_s': 150, 'model_timeout_s': 75, 'proposal_timeout_s': 300,
        'limits': {'rollout': 11200, 'model_call': 27}, 'budget_owner': 'skill_group_continual_v4',
        'notes': [
            'V4 changes only native skill compilation relative to V3: guaranteed-exit pruning retains lexical bindings, and provably false method guards retain evaluation while omitting unreachable version bodies. The correction has separate audited 90-execution native parity and exact rejected-population replay evidence. Existing native API validation, proposal contracts and frozen predecessors remain unchanged.',
            'The task orders, seen-prefix isolation, acquisition rule, version-retention rules, search budget, calibration gates and evaluation bank remain the same as V3. Banks are reused for paired corrective research, not independently fresh confirmation. No previous learned candidate, competence samples or calibration/evaluation outcomes initialize these fresh branches.',
            'Three cyclic orders of three two-task arrival batches. Each of the six PSM tasks appears early, middle and late once. These are batch-order comparisons, not six single-task update stages.',
            'Joint searches boundaries and retains at most four active versions; fixed searches versions under fixed four-statement boundaries; single searches boundaries but deploys exactly one active version.',
            'Each branch/order/stage makes one Astra request for two candidates, with equal request ceilings. Rejected proposals still consume their slot; local validation feedback may enter the next stage.',
            'Each candidate is physically remeasured on all seen development tasks: observed-original parity, up to two separated group probes per scene/version, all fixed versions, and learned routing for multi-version arms. For each version, select earliest and farthest structurally possible group; potential applicability is not a guarantee of body execution. All skipped-group feasibility decisions are retained.',
            'Retained-version proposals must retain at least one exact previous active version; others may be retired. Revised versions need new identifiers. Single projection removes inactive bodies before deployment.',
            'New-task and old-task evidence are distinguished in proposals. No future-task source, calibration outcome or evaluation outcome enters a model view. Public API references are shared.',
            'Development has two scene clusters per manipulation task, one clean and one strong. This small learning bank does not provide ten-seed statistical support; final evaluations do.',
            'Each proposed update is screened against the incumbent on fresh per-stage clean/strong calibration scenes. All observed old-task successes must persist, with an overall completion or utility improvement. Unknown evidence rejects the update.',
            'All 27 checkpoint plans freeze after learning and before the first evaluation. Tests of earlier saved checkpoints run after training to prevent evaluation feedback from entering later updates.',
            'Every checkpoint evaluates all ten tasks x ten clean scenes plus six PSM x ten strong scenes, 160 cases. Four ECM tasks explicitly use original fallback. Future PSM tasks in checkpoint evaluations measure forward transfer, never guide learning.',
            'The initial original evaluation is physically executed once and shared. Otherwise each checkpoint receives full paid execution. Repeated checkpoints and shared scenes are paired/correlated, not independent task samples.',
            'The enumerated worst case is 11008 native executions and 27 model requests; 11200 is a hard ceiling, not a retry allowance. Candidate or gate rejection can reduce this count. A compatible immutable ledger supports five-digit rollout slots without recycling failures.',
            'Existing parent-program generation, earlier compiler tests and factorial studies are historical costs. No learned factorial candidate, competence sample or evaluation result initializes these fresh continual branches.',
            'This study complements the separate A/B/stack/joint factorial. It supplies sequential-task orders, fixed-structure and single-version controls, backward effects and forward transfer; it is not a cross-environment generality claim.']})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'limits': m['limits'],
        'cases': {s: sum(c['split'] == s for c in cases) for s in ('development', 'calibration', 'evaluation')}}), flush=True)


def dispatch(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for path, expected in m['inputs'].items():
        if sha(out/path) != expected: raise ValueError('frozen input drift')
    for path, expected in m['external_inputs'].items():
        if sha(ROOT/path) != expected: raise ValueError('historical input drift')
    published = subprocess.check_output(['git', 'show', 'origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()], cwd=ROOT)
    if json.loads(published) != m: raise ValueError('publish protocol before execution')
    key = Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    dev = [c for c in m['cases'] if c['split'] == 'development']
    evaluation = [c for c in m['cases'] if c['split'] == 'evaluation']
    with suite_lock(out):
        ledger = ContinualBudget(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original, _ = matrix(out, m, dev, 'development/original', None, None, ledger, None)
        checkpoints = {}
        for order_index, order in enumerate(m['orders']):
            for branch in m['branches']:
                current, rejected = copy.deepcopy(ORIGINAL), None
                registry = {'candidate_ids': [], 'version_ids': []}
                for stage, batch in enumerate(order):
                    label = f'order{order_index}/{branch}/stage{stage}'
                    seen = prefix(order, stage)
                    cases = [c for c in dev if c['program'] in seen]
                    calibration = [c for c in m['cases'] if c['split'] == 'calibration' and c['order'] == order_index and c['stage'] == stage]
                    current, rejected, registry = update(out, m, cases, calibration, original, current, order_index=order_index, new_programs=batch,
                        branch=branch, stage=stage, label=label, rejected=rejected, registry=registry, ledger=ledger, api_key=key)
                    checkpoints[label] = {'plan': copy.deepcopy(current), 'seen_programs': list(seen), 'new_programs': batch,
                                          'order': order_index, 'branch': branch, 'stage': stage}
        write_new(out/'evaluation-plan.json', seal({'checkpoints': checkpoints, 'budget_before_evaluation': ledger.summary()}))
        rows, _ = matrix(out, m, evaluation, 'evaluation/original', None, None, ledger, None)
        scores = {'original': summarize(rows, evaluation)}
        for label, checkpoint in checkpoints.items():
            plan = checkpoint['plan']
            rows, _ = matrix(out, m, evaluation, 'evaluation/'+label, plan['candidate'], plan['policy'], ledger, plan['ref'])
            scores[label] = summarize(rows, evaluation)
        write_new(out/'results.json', {'schema': 'skill-group-continual-results-v1', 'status': 'finished',
            'manifest_sha256': m['sha256'], 'scores': scores, 'budget': ledger.summary(),
            'evaluation_plan_sha256': sha(out/'evaluation-plan.json')})
        print(json.dumps({'status': 'finished', 'checkpoints': len(checkpoints), 'budget_consumed': ledger.summary()['consumed']}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if args.prepare == args.run: parser.error('exactly one of --prepare or --run')
    (prepare if args.prepare else dispatch)(args.out.resolve())


if __name__ == '__main__': main()
