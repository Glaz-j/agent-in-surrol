"""Full adaptive program/monitor/layout A/B/stack/joint experiment in native PyRUA."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read, write_new, sha, digest, seal, verify_seal
from repro.program_learning.analysis import python_cells
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes, propose
from repro.paired.suite import suite_lock
from repro.counterexample_search.domain import pool
from repro.adaptive_monitor.scenarios import CLEAN, STRONG, MIXED, NOVEL, ECM, specification
from repro.adaptive_monitor.proposal import SYSTEM, TOOL, validate_population
from repro.adaptive_monitor.feedback import counterexamples
from repro.adaptive_monitor.engine import matrix, acquire, physical_parity, NO_CUT
from repro.adaptive_monitor.evidence import risk_summary
from repro.adaptive_monitor.selection import select, calibrate
from repro.monitor_factorial.learning import fitness, fit_values, learned_policy, archive
from scripts.run_monitor_factorial import implementation as prior_implementation, NONE, FIXED, NOOP

PRIOR = 'runs/monitor-factorial-v1-20261112'
SOURCES = 'runs/repair-transfer-controls-v2-20261112'
BRANCHES = ('A', 'random_search', 'joint')


def implementation():
    paths = [Path(__file__).resolve(), *sorted((ROOT/'repro/adaptive_monitor').glob('*.py')),
             ROOT/'repro/counterexample_search/domain.py', ROOT/'repro/boundary_learning/compiler.py',
             ROOT/'repro/efficiency/scenarios.py', ROOT/'repro/deployment/measurement.py']
    return {'factorial': prior_implementation(),
            'adaptive_files': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    cases = []
    external = {}
    parents = {}
    for i in range(13):
        p = ROOT/(PRIOR if i < 3 else SOURCES)/'parents'/f'{i}.json'
        parents[i] = read(p)
        write_new(out/'parents'/f'{i}.json', parents[i])
        external[p.relative_to(ROOT).as_posix()] = sha(p)
    for i, parent in parents.items():
        if i < 3:
            write_new(out/'pools'/f'{i}.json', pool(parent['task'], parent['max_episode_steps']))
            specifications = [('development', (1300,), (('clean', CLEAN), ('strong', STRONG), ('mixed', MIXED))),
                              ('calibration', (1302, 1303), (('clean', CLEAN), ('strong', STRONG), ('mixed', MIXED)))]
        else:
            conditions = (('clean', CLEAN),) if parent['task'] in ECM else (('clean', CLEAN), ('strong', STRONG), ('novel', NOVEL))
            specifications = [('evaluation', tuple(range(1310, 1320)), conditions)]
        for split, seeds, conditions in specifications:
            for seed in seeds:
                for condition, parameters in conditions:
                    spec = specification(parameters, parent['task'], parent['max_episode_steps'])
                    cases.append({'id': f'{split}-p{i}-s{seed}-{condition}', 'split': split, 'program': i,
                                  'seed': seed, 'condition': spec['condition'], 'condition_group': condition,
                                  'parameters': parameters, 'cluster': f'p{i}-s{seed}'})
    pp = ROOT/PRIOR/'seed-pair.json'
    pair = read(pp)
    external[pp.relative_to(ROOT).as_posix()] = sha(pp)
    context_path = ROOT/PRIOR/'training-context.json'
    external[context_path.relative_to(ROOT).as_posix()] = sha(context_path)
    seed = {'pair': pair, 'layout': NO_CUT}
    write_new(out/'seed-candidate.json', seed)
    write_new(out/'training-context.json', {'api_reference': read(context_path)['api_reference'],
        'source_programs': [[c['code'] for c in python_cells(parents[i]['responses'])] for i in range(3)],
        'native_horizon': 50, 'shared_historical_candidate': seed,
        'objective': 'Native success, regression and silent-failure risk, then all physical, observation and model inference costs.'})
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))}
    m = seal({'schema': 'adaptive-monitor-factorial-v1', 'implementation': implementation(), 'inputs': inputs,
        'external_inputs': external, 'cases': cases, 'branches': list(BRANCHES), 'rounds': 2, 'candidates_per_round': 2,
        'development_seed': 1300, 'acquisition_rounds': 3, 'random_seed': 823741,
        'checkpoint_cap_per_case': 2, 'thresholds': [-.03, 0., .03],
        'limits': {'model_call': 1100, 'rollout': 4500}, 'budget_owner': 'adaptive_monitor_factorial_v1',
        'workers': 2, 'watchdog_s': 150, 'model_timeout_s': 75, 'proposal_timeout_s': 300,
        'prior_ref': {'path': pp.relative_to(ROOT).as_posix(), 'sha256': sha(pp)},
        'notes': [
            'A and random-search optimize the same program/monitor/layout object with fixed checks; only adaptive versus random physical acquisition differs.',
            'Joint fits a warm allocator before adaptive trials, uses its actual outcomes in acquisition, refits after new probes, and feeds learned scores to the next proposal.',
            'B-only fits the shared fixed seed on nine predetermined development cases; it consumes no adaptive acquisition outcome.',
            'Stack fits A samples only after immutable A selection. A model views exclude fitted allocation models and learned-policy outcomes.',
            'Every candidate receives the same nine development cases, up to two probe checkpoints per case and three online model probes; acquired cases add no extra online probe quota.',
            'Three adaptive/random rounds per training program use complete paired executions. Kernel exploration divides by step+query+token+model-time resource units; not a calibrated posterior.',
            'Known shared seed learning cost remains historical. New native/model attempts and rejected or unknown outcomes retain budget slots.',
            'Compiled layouts must preserve exact no-intervention physics against the same candidate without extra cuts; failed parity rejects the candidate without rewriting it.',
            'Independent calibration uses two scenes and requires no native-success regression and no increased observed silent-failure count relative to fixed checks.',
            'Silent failure means failed completion with no raised monitor alarm or requested repair/model escalation; it is not event-level false-positive ground truth or a safety guarantee.',
            'Final evaluation: ten tasks x ten clean scenes, six PSM x ten strong scenes, six PSM x ten novel onset/duration/gain scenes: 220 cases per arm.',
            'Evaluation source programs differ from training programs. Three new PSM families test learner transfer; four ECM tasks execute explicitly declared original fallback.',
            'All ten evaluation plans are sealed before the first evaluation. Researchers have historical SurRoL exposure; no held-out outcomes enter model proposals.',
            'Joint pays nine additional warm learned-policy executions per candidate so its adaptive surrogate never mixes fixed-policy and learned-policy labels.',
            'Up to 4,234 physical attempts and 1,044 model requests are implied by the enumerated schedule; the larger hard limits are ceilings, not a target or a retry allowance.',
            'This study completes the expanded monitor experiment only; diagnosis transfer and skill structure/continual-learning requirements remain separate.']})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'limits': m['limits'],
                      'cases': {s: sum(c['split'] == s for c in cases) for s in ('development', 'calibration', 'evaluation')}}))


def proposal_view(out, records, branch, rnd, *, examples, chars):
    valid = [r for r in records.values() if r.get('status') == 'valid_candidate']
    key = 'aux_score' if branch == 'joint' else 'fixed_score'
    selected = sorted(valid, key=lambda r: (-r[key]['successes'], -r[key]['utility'], r['pid']))[:2]
    views = []
    for r in selected:
        histories = read(out/r['histories_path'])
        history = [h for hs in histories.values() for h in hs]
        ev = counterexamples(out, history, limit=examples, chars_per_episode=chars)
        for e in ev:
            control, monitored = e['paired_execution']['control'], e['paired_execution']['monitored']
            if control.get('executed_source') == monitored.get('executed_source'):
                control.pop('executed_source', None)
                control['same_source_as_monitored'] = True
        v = {'candidate': r['candidate'], 'fixed_score': r['fixed_score'], 'fixed_risk': r['fixed_risk'], 'counterexamples': ev}
        samples = read(out/r['samples_path'])
        v['paired_action_values'] = [{k: s[k] for k in ('action', 'features', 'value')}
                                    for s in sorted(samples, key=lambda s: (s['value'], s['id']))[:4]]
        if branch == 'joint': v.update(allocation_model=r['model'], learned_score=r['aux_score'], learned_risk=r['aux_risk'])
        views.append(v)
    return {'branch': branch, 'round': rnd, 'training': read(out/'training-context.json'), 'candidate_feedback': views,
            'feedback_limits': {'candidates': 2, 'examples_per_candidate': examples, 'chars_per_episode': chars}}


def selection(out, branch, records, original, original_risk):
    key = 'aux_score' if branch == 'joint' else 'fixed_score'
    risk_key = 'aux_risk' if branch == 'joint' else 'fixed_risk'
    scores = {'original': fitness(original, original)}
    risks = {'original': original_risk}
    for name, r in records.items():
        if r.get('status') == 'valid_candidate': scores[name], risks[name] = r[key], r[risk_key]
    selected = select(scores, risks)
    write_new(out/'search'/branch/'selection.json', {'selected': selected, 'scores': scores, 'risks': risks, 'cost_quality_archive': archive(scores)})
    if selected is None: raise RuntimeError('no eligible original or learned program')
    return ({'candidate': None, 'ref': None, 'model': None, 'pid': 'original', 'samples_path': None}
            if selected == 'original' else records[selected])


def dispatch(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for p, h in m['inputs'].items():
        if sha(out/p) != h: raise ValueError('input drift')
    for p, h in m['external_inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('historical input drift')
    if json.loads(subprocess.check_output(['git', 'show', 'origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()], cwd=ROOT)) != m:
        raise ValueError('publish protocol before execution')
    key = Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    splits = {s: [c for c in m['cases'] if c['split'] == s] for s in ('development', 'calibration', 'evaluation')}
    dev = splits['development']
    seed = read(out/'seed-candidate.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = matrix(out, m, dev, 'parity/original', None, None, ledger, None)
        maximal = matrix(out, m, dev, 'parity/maximal', {'pair': NOOP, 'layout': {
            'priority_expression': 'move + grip + observe + both', 'max_new_boundaries': 12}}, NONE, ledger, {'kind': 'maximal_layout_parity'})
        if not physical_parity(out, original, maximal): raise RuntimeError('native maximal-layout parity failed')
        write_new(out/'parity.json', {'valid': True, 'episodes': 18})
        original_risk = risk_summary(out, original)
        common = acquire(out, m, dev, 'seed', seed, m['prior_ref'], ledger, original, branch='seed')
        branches = {}
        for branch in BRANCHES:
            records = {'seed': common}
            for rnd in range(m['rounds']):
                for examples, chars in ((3, 4000), (2, 2500), (1, 1200)):
                    view = proposal_view(out, records, branch, rnd, examples=examples, chars=chars)
                    raw = request_bytes([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], TOOL)
                    if len(raw) <= 128000: break
                if len(raw) > 128000: raise ValueError('bounded model view exceeds request cap')
                base = out/'search'/branch/f'round{rnd}'
                write_new(base/'view.json', view)
                with (base/'request.planned.json').open('xb') as f: f.write(raw)
                used = [r['candidate']['pair']['id'] for r in records.values()]
                result = propose(raw, TOOL, base/'proposal', ledger, lambda v: validate_population(v, used_ids=used),
                                 api_key=key, timeout_s=m['proposal_timeout_s'])
                if result['status'] != 'valid_proposal': continue
                ref = {'path': (base/'proposal/submission.json').relative_to(ROOT).as_posix(), 'sha256': sha(base/'proposal/submission.json')}
                for candidate in read(base/'proposal/submission.json')['candidates']:
                    name = candidate['pair']['id']
                    records[name] = acquire(out, m, dev, branch+'/'+name, candidate, ref, ledger, original, branch=branch)
            branches[branch] = selection(out, branch, records, original, original_risk)
        a = branches['A']
        stack_model = fit_values(read(out/a['samples_path'])) if a['samples_path'] else None
        write_new(out/'stack-fit.json', {'A_selection_sha256': sha(out/'search/A/selection.json'), 'model': stack_model,
                  'source_samples_sha256': sha(out/a['samples_path']) if a['samples_path'] else None})
        learned = {'B': (common, common['model']), 'stack': (a, stack_model), 'joint': (branches['joint'], branches['joint']['model'])}
        calibrated = {}
        for name, (record, model) in learned.items():
            if record['candidate'] is None:
                calibrated[name] = None
                write_new(out/'calibration'/name/'selection.json', {'fallback': 'original', 'threshold': None})
                continue
            reference = matrix(out, m, splits['calibration'], f'calibration/{name}/fixed', record['candidate'], FIXED, ledger, record['ref'])
            options = {t: matrix(out, m, splits['calibration'], f'calibration/{name}/t{t}', record['candidate'], learned_policy(model, t), ledger, record['ref'])
                       for t in m['thresholds']}
            decision = calibrate(out, options, reference)
            write_new(out/'calibration'/name/'selection.json', decision)
            calibrated[name] = FIXED if decision['threshold'] is None else learned_policy(model, decision['threshold'])
        joint = branches['joint']
        plans = {'original': {'candidate': None, 'policy': None, 'ref': None},
                 'seed_fixed': {'candidate': seed, 'policy': FIXED, 'ref': m['prior_ref']}}
        for name in ('A', 'random_search'):
            record = branches[name]
            plans[name] = {'candidate': record['candidate'], 'policy': FIXED if record['candidate'] else None, 'ref': record['ref']}
        for name, (record, model) in learned.items():
            plans[name] = {'candidate': record['candidate'], 'policy': calibrated[name], 'ref': record['ref']}
        # Runtime-policy controls share the selected joint executable. If joint
        # selected original, use the common seed for meaningful monitoring controls.
        control_record = joint if joint['candidate'] is not None else common
        for name in ('threshold', 'periodic', 'direct_replan'):
            plans[name] = {'candidate': control_record['candidate'], 'ref': control_record['ref'],
                           'policy': {'kind': name, 'max_model_calls': int(name == 'direct_replan')}}
        write_new(out/'evaluation-plan.json', plans)
        evaluation = {}
        for name, plan in plans.items():
            evaluation[name] = matrix(out, m, splits['evaluation'], 'evaluation/'+name, plan['candidate'], plan['policy'], ledger, plan['ref'])
            write_new(out/'checkpoints'/f'evaluation-{name}.json', {'score': fitness(evaluation[name], evaluation['original']),
                       'risk': risk_summary(out, evaluation[name]), 'budget': ledger.summary()})
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                  'evaluation_plan_sha256': sha(out/'evaluation-plan.json'),
                  'scores': {k: fitness(v, evaluation['original']) for k, v in evaluation.items()},
                  'risks': {k: risk_summary(out, v) for k, v in evaluation.items()}, 'budget': ledger.summary()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--run', action='store_true')
    args = p.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT): raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__ == '__main__': main()
