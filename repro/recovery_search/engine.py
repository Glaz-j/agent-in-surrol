"""Native physical matrices, paired action learning and adaptive acquisitions."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

from repro.program_learning.artifacts import ROOT, read, write_new, sha, digest
from repro.monitor_learning.learning import runtime_valid
from repro.monitor_factorial.learning import fitness, fit_values, learned_policy
from repro.paired.process_watchdog import run_process
from repro.adaptive_monitor.acquisition import choose as acquire_choice
from repro.adaptive_monitor.proposal import compile_candidate
from repro.adaptive_monitor.scenarios import specification, ECM
from repro.adaptive_monitor.evidence import observed_alarms, pair_value, risk_summary
from scripts.run_monitor_factorial import NONE, FIXED, pair_check, points, select_points, priority, sample

NO_CUT = {'priority_expression': '0', 'max_new_boundaries': 0}
COMPILED = {}


def application(parent, candidate, ref):
    key = digest({'parent': parent, 'candidate': candidate, 'ref': ref})
    if key not in COMPILED:
        try:
            if candidate is None: app = {'program': parent, 'kind': 'original'}
            elif parent['task'] in ECM: app = {'program': parent, 'kind': 'ecm_original_fallback'}
            else: app = compile_candidate(parent, candidate, ref)
        except Exception as exc: app = {'compilation_error': type(exc).__name__}
        COMPILED[key] = app
    return COMPILED[key]


def execute_one(out, m, c, label, program, policy, ledger):
    if m['limits'] != ledger.config['limits'] or m['budget_owner'] != ledger.config['owner']:
        raise ValueError('worker budget configuration differs from reserved ledger')
    dest = out/label/c['id']
    spec = specification(c['parameters'], program['task'], program['max_episode_steps'])
    case = {'id': dest.relative_to(out).as_posix(), 'seed': c['seed'], 'condition': spec['condition']}
    claim = ledger.claim('rollout', digest({'program': program['sha256'], 'case': case, 'policy': policy, 'scenario_sha256': digest(spec)}))
    jp = dest.parent/(dest.name+'-job.json')
    write_new(jp, {'program': program, 'case': case, 'policy': policy, 'scenario_parameters': c['parameters'],
                  'implementation': m['implementation'], 'manifest_sha256': m['sha256'], 'claim': claim,
                  'out': dest.relative_to(ROOT).as_posix(), 'budget_path': ledger.root.relative_to(ROOT).as_posix(),
                  'budget_limits': m['limits'], 'budget_owner': m['budget_owner'], 'model_timeout_s': m['model_timeout_s']})
    process = run_process([sys.executable, '-m', 'repro.adaptive_monitor.episode', '--job', str(jp)], ROOT, dest/'process.log', m['watchdog_s'])
    write_new(dest/'process.json', process)
    r = read(dest/'result.json') if (dest/'result.json').exists() else None
    valid = runtime_valid(dest, r, process)
    models = [read(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))]
    model_wall = sum(v['wall_s'] for v in models) if r and len(models) == r['model_calls'] else None
    receipt = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
               'result_sha256': sha(dest/'result.json') if r else None, 'valid': valid,
               'model_result_hashes': {p.relative_to(dest).as_posix(): sha(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))}}
    write_new(dest/'receipt.json', receipt)
    ledger.settle(claim, status=('completed' if r['success'] else 'task_failure') if valid else 'runtime_error',
                  evidence_sha256=sha(dest/'receipt.json'), costs={
                      'env_steps': r.get('env_steps') if r else None,
                      'public_state_queries': r.get('public_state_queries') if r else None,
                      'episode_wall_s_including_model_wait': r.get('total_wall_s') if r else None})
    print(json.dumps({'case': case['id'], 'valid': valid, 'success': r.get('success') if r else None}), flush=True)
    return {'result': r, 'valid': valid, 'receipt': receipt, 'model_wall_s': model_wall,
            'result_path': (dest/'result.json').relative_to(out).as_posix()}


def matrix(out, m, cases, label, candidate, policy, ledger, ref):
    plans = {}
    rows = {}
    for i in sorted({c['program'] for c in cases}):
        app = application(read(out/'parents'/f'{i}.json'), candidate, ref)
        write_new(out/'applications'/label/f'{i}.json', app)
        if 'program' in app: plans[i] = app['program']
    def job(c):
        program = plans[c['program']]
        effective = None if candidate is None or program['task'] in ECM else policy
        return c['id'], execute_one(out, m, c, label, program, effective, ledger)
    with ThreadPoolExecutor(max_workers=m['workers']) as executor:
        rows.update(dict(executor.map(job, [c for c in cases if c['program'] in plans])))
    for c in cases:
        if c['id'] not in rows: rows[c['id']] = {'valid': False, 'result': None, 'model_wall_s': None, 'compilation_error': True}
    rows = {c['id']: rows[c['id']] for c in cases}
    write_new(out/'matrices'/(label+'.json'), rows)
    return rows


def physical_parity(out, left, right):
    if set(left) != set(right): raise ValueError('parity case coverage differs')
    if not all(r['valid'] for r in [*left.values(), *right.values()]): return False
    for cid, a in left.items():
        b = right[cid]
        pair_check(a['result'], b['result'])
        for key in ('success', 'env_steps', 'public_state_queries'):
            if a['result'][key] != b['result'][key]: return False
        for filename in ('actions.json', 'final_state.json'):
            if sha((out/a['result_path']).parent/filename) != sha((out/b['result_path']).parent/filename): return False
    return True


def probes(out, m, cases, pid, stage, control, programs, ledger, *, models):
    selected = {c['id']: select_points(points(out, control[c['id']]), m['checkpoint_cap_per_case']) for c in cases}
    jobs = []
    for c in cases:
        for point in selected[c['id']]:
            for action in ('check', 'repair', 'refresh'):
                if action == 'refresh' and point['features'][7] <= .5: continue
                jobs.append((c, point, action))
    if models:
        for i in range(3):
            options = [(c, p) for c in cases if c['program'] == i for p in selected[c['id']]]
            if options:
                c, p = min(options, key=lambda cp: (bool(control[cp[0]['id']]['result']['success']), priority(cp[1]), cp[0]['id'], cp[1]['index']))
                jobs.append((c, p, 'model'))
    base = f'learning/{pid}/{stage}'
    write_new(out/base/'probe-plan.json', {'selected': selected, 'jobs': [{'case': c, 'point': p, 'action': a} for c, p, a in jobs]})
    def job(values):
        c, p, a = values
        label = f'development/{pid}/{stage}/probe-{p["index"]}-{a}'
        row = execute_one(out, m, c, label, programs[c['program']],
                          {'kind': 'probe', 'checkpoint': p['index'], 'action': a, 'max_model_calls': int(a == 'model')}, ledger)
        value, reason = sample(out, c, a, p, control[c['id']], row, pid+'/'+stage)
        return {'case': c['id'], 'point': p, 'action': a, 'row': row, 'sample': value, 'excluded_reason': reason}
    with ThreadPoolExecutor(max_workers=m['workers']) as executor: results = list(executor.map(job, jobs))
    write_new(out/base/'probe-results.json', results)
    return [r['sample'] for r in results if r['sample'] is not None]


def pair_record(out, c, left, right, label):
    if left['valid'] and right['valid']: pair_check(left['result'], right['result'])
    evidence = observed_alarms((out/right['result_path']).parent) if right['valid'] else None
    value = pair_value(left, right, evidence)
    r = {'program': c['program'], 'candidate': c['condition'], 'seed': c['seed'],
         'rows': {'control': left, 'monitored': right}, 'monitor_events': evidence, 'evidence': value}
    path = out/label/'pair.json'
    write_new(path, r)
    return {'candidate': c['condition'], **value, 'pair_path': path.relative_to(out).as_posix(), 'pair_sha256': sha(path)}


def acquire(out, m, dev, pid, candidate, ref, ledger, original, *, branch):
    base = 'development/'+pid
    control = matrix(out, m, dev, base+'/none', candidate, NONE, ledger, ref)
    if pid != 'seed':
        no_layout = matrix(out, m, dev, base+'/unsplit', {**candidate, 'layout': NO_CUT}, NONE, ledger, ref)
        parity = physical_parity(out, control, no_layout)
        write_new(out/'learning'/pid/'parity.json', {'valid': parity})
        if not parity:
            rejected = {'status': 'invalid_layout_parity', 'candidate': candidate, 'pid': pid, 'ref': ref}
            write_new(out/'learning'/pid/'record.json', rejected)
            return rejected
    fixed = matrix(out, m, dev, base+'/fixed', candidate, FIXED, ledger, ref)
    programs = {i: read(out/'applications'/base/'none'/f'{i}.json')['program'] for i in range(3)}
    samples = probes(out, m, dev, pid, 'warm', control, programs, ledger, models=True)
    warm_model = fit_values(samples) if branch in ('seed', 'joint') else None
    if warm_model is not None: write_new(out/'learning'/pid/'warm-model.json', warm_model)
    search_policy = learned_policy(warm_model) if branch == 'joint' else FIXED
    # Every surrogate's outcomes must come from its SAME frozen runtime policy.
    # Joint therefore pays again to evaluate its warm learned allocator; fixed
    # checks are training data for B, not labels for that allocator's failures.
    warm_search = (matrix(out, m, dev, base+'/warm_search', candidate, search_policy, ledger, ref)
                   if branch == 'joint' else fixed)
    histories = {i: [] for i in range(3)}
    for c in dev:
        histories[c['program']].append(pair_record(out, c, control[c['id']], warm_search[c['id']], f'acquisition/{pid}/warm/'+c['id']))
    new_cases = []
    new_control = {}
    if branch != 'seed':
        write_new(out/'learning'/pid/'acquisition-policy.json', search_policy)
        for i in range(3):
            candidates = read(out/'pools'/f'{i}.json')
            parent = read(out/'parents'/f'{i}.json')
            for step in range(m['acquisition_rounds']):
                mode = 'random' if branch == 'random_search' else 'adaptive'
                d = acquire_choice(candidates, histories[i], mode=mode, random_seed=m['random_seed']+100*i+step,
                                   horizon=parent['max_episode_steps'])
                label = f'acquisition/{pid}/p{i}/round{step}'
                write_new(out/label/'decision.json', d)
                selected = next(c for c in candidates if c['id'] == d['selected'])
                c = {'id': f'adaptive-p{i}-round{step}', 'split': 'acquisition', 'program': i,
                     'seed': m['development_seed'], 'condition': selected['id'], 'parameters': selected['parameters'],
                     'cluster': f'p{i}-s{m["development_seed"]}'}
                write_new(out/label/'case.json', c)
                with ThreadPoolExecutor(max_workers=2) as executor:
                    a = executor.submit(execute_one, out, m, c, label+'/none', programs[i], NONE, ledger)
                    b = executor.submit(execute_one, out, m, c, label+'/monitored', programs[i], search_policy, ledger)
                    left, right = a.result(), b.result()
                histories[i].append(pair_record(out, c, left, right, label))
                new_cases.append(c)
                new_control[c['id']] = left
        samples += probes(out, m, new_cases, pid, 'acquired', new_control, programs, ledger, models=False)
    write_new(out/'learning'/pid/'histories.json', histories)
    write_new(out/'learning'/pid/'samples.json', samples)
    model = fit_values(samples) if branch in ('seed', 'joint') else None
    if model is not None: write_new(out/'learning'/pid/'value-model.json', model)
    policy = learned_policy(model) if model is not None else {'kind': 'periodic', 'max_model_calls': 0}
    aux = matrix(out, m, dev, base+'/aux', candidate, policy, ledger, ref)
    record = {'status': 'valid_candidate', 'candidate': candidate, 'ref': ref, 'pid': pid,
              'none': control, 'fixed': fixed, 'aux': aux, 'model': model,
              'fixed_score': fitness(fixed, original), 'aux_score': fitness(aux, original),
              'fixed_risk': risk_summary(out, fixed), 'aux_risk': risk_summary(out, aux),
              'samples_path': f'learning/{pid}/samples.json', 'histories_path': f'learning/{pid}/histories.json'}
    write_new(out/'learning'/pid/'record.json', record)
    return record
