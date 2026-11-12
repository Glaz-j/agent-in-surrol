"""Paid native interventions for learning group structure and retained versions."""
from concurrent.futures import ThreadPoolExecutor

from repro.program_learning.artifacts import read, write_new, digest, sha
from repro.skill_group_specialization.compiler import compile_groups
from repro.skill_groups.routing import fit_router
from repro.adaptive_monitor.engine import execute_one
from repro.monitor_factorial.learning import fitness
from scripts.run_monitor_factorial import pair_check
from .evidence import group_events, select_points, paired_sample, structure_metrics

COMPILED = {}


def application(parent, candidate, policy, ref):
    key = digest({'parent': parent, 'candidate': candidate, 'policy': policy, 'ref': ref})
    if key not in COMPILED:
        scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
        if candidate is None:
            app = {'kind': 'original', 'program': parent}
        elif not any(v['scope'] == scope for v in candidate['versions']):
            app = {'kind': 'unsupported_interface_original_fallback', 'program': parent}
        else:
            try: app = {'kind': 'compiled', **compile_groups(parent, candidate['structure'], candidate['versions'], ref, policy)}
            except (ValueError, TypeError, SyntaxError) as exc:
                app = {'kind': 'compilation_original_fallback', 'program': parent, 'error_type': type(exc).__name__}
        COMPILED[key] = app
    return COMPILED[key]


def matrix(out, m, cases, label, candidate, policy, ledger, ref):
    apps = {}
    for i in sorted({c['program'] for c in cases}):
        apps[i] = application(read(out/'parents'/f'{i}.json'), candidate, policy, ref)
        write_new(out/'applications'/label/f'{i}.json', apps[i])
    def job(c):
        return c['id'], execute_one(out, m, c, label, apps[c['program']]['program'], None, ledger)
    with ThreadPoolExecutor(max_workers=m['workers']) as executor: rows = dict(executor.map(job, cases))
    write_new(out/'matrices'/(label+'.json'), rows)
    return rows, apps


def control_parity(out, original, observed):
    if set(original) != set(observed): raise ValueError('native parity case coverage differs')
    if not all(row['valid'] for row in [*original.values(), *observed.values()]): return False
    for cid, base in original.items():
        row = observed[cid]
        pair_check(base['result'], row['result'])
        a, b = (out/base['result_path']).parent, (out/row['result_path']).parent
        ev = group_events(out, row)
        if any(e['version'] != 'original' for e in ev['entry']) or any(e['applied'] for e in ev['dispatch']): return False
        if any(sha(a/f) != sha(b/f) for f in ('actions.json', 'final_state.json')): return False
        if any(base['result'][k] != row['result'][k] for k in ('success', 'env_steps')): return False
        if row['result']['public_state_queries'] != base['result']['public_state_queries']+len(ev['entry']): return False
    return True


def probes(out, m, cases, label, candidate, control, ledger, ref):
    selected = {c['id']: select_points(group_events(out, control[c['id']]), m['checkpoint_cap_per_case']) for c in cases}
    jobs = []
    for c in cases:
        for point in selected[c['id']]:
            for version in candidate['versions']:
                if version['scope'] == point['group']['scope']: jobs.append((c, point, version))
    write_new(out/'learning'/label/'probe-plan.json', {'selected': selected,
        'jobs': [{'case': c, 'point': p, 'version': v['id']} for c, p, v in jobs]})
    # Compile each actual probe policy once per parent, before dispatching its
    # cases. Its original context/argument evaluation is still executed live.
    apps = {}
    for c, p, v in jobs:
        key = (c['program'], p['index'], v['id'])
        if key not in apps:
            app = application(read(out/'parents'/f'{c["program"]}.json'), candidate,
                {'kind': 'probe', 'index': p['index'], 'version': v['id']}, ref)
            if app['kind'] != 'compiled': raise ValueError('development probe compilation failed')
            apps[key] = app
            write_new(out/'applications'/('development/'+label)/f'probe-{p["index"]}-{v["id"]}'/f'{c["program"]}.json', app)
    def job(item):
        c, p, v = item
        program = apps[(c['program'], p['index'], v['id'])]['program']
        row = execute_one(out, m, c, f'development/{label}/probe-{p["index"]}-{v["id"]}', program, None, ledger)
        sample, reason = paired_sample(out, c, v, p, control[c['id']], row, label)
        return {'case': c['id'], 'point': p, 'version': v['id'], 'row': row, 'sample': sample, 'excluded_reason': reason}
    with ThreadPoolExecutor(max_workers=m['workers']) as executor: records = list(executor.map(job, jobs))
    write_new(out/'learning'/label/'probe-results.json', records)
    return records


def acquire(out, m, cases, label, candidate, ledger, ref, original, *, fit):
    observed, apps = matrix(out, m, cases, 'development/'+label+'/observed', candidate,
                            {'kind': 'fixed', 'version': 'original'}, ledger, ref)
    parity = all(app['kind'] == 'compiled' for app in apps.values()) and control_parity(out, original, observed)
    write_new(out/'learning'/label/'parity.json', {'valid': parity})
    if not parity:
        record = {'status': 'invalid_group_parity', 'candidate': candidate, 'ref': ref, 'observed': observed}
        write_new(out/'learning'/label/'record.json', record)
        return record
    interventions = probes(out, m, cases, label, candidate, observed, ledger, ref)
    samples = [r['sample'] for r in interventions if r['sample'] is not None]
    write_new(out/'learning'/label/'samples.json', samples)
    fixed = {}
    for v in candidate['versions']:
        fixed[v['id']], _ = matrix(out, m, cases, f'development/{label}/fixed-{v["id"]}', candidate,
                                   {'kind': 'fixed', 'version': v['id']}, ledger, ref)
    scores = {v: fitness(rows, original) for v, rows in fixed.items()}
    eligible = [v for v, s in scores.items() if s['eligible']]
    best = min(eligible, key=lambda v: (-scores[v]['successes'], scores[v]['regressions'], -scores[v]['utility'], v)) if eligible else None
    model, learned = None, None
    if fit:
        model = fit_router(samples)
        write_new(out/'learning'/label/'value-model.json', model)
        policy = {'kind': 'learned', 'models': model['models'], 'threshold': 0.}
        learned, _ = matrix(out, m, cases, 'development/'+label+'/learned', candidate, policy, ledger, ref)
    all_rows = [*observed.values(), *[r['row'] for r in interventions], *[r for rows in fixed.values() for r in rows.values()],
                *([] if learned is None else learned.values())]
    known = all(r.get('result') and r['result'].get('env_steps') is not None and r['result'].get('public_state_queries') is not None for r in all_rows)
    validation_cost = sum(r['result']['env_steps']+2*r['result']['public_state_queries'] for r in all_rows) if known else None
    record = {'status': 'valid_candidate', 'candidate': candidate, 'ref': ref, 'label': label,
        'observed': observed, 'fixed': fixed, 'fixed_scores': scores, 'best_fixed_version': best,
        'learned': learned, 'model': model, 'learned_score': fitness(learned, original) if learned is not None else None,
        'samples_path': f'learning/{label}/samples.json', 'metrics': structure_metrics(apps, samples),
        'native_validation_attempts': len(all_rows), 'validation_resource_units': validation_cost,
        'scope': 'full paid group-version trials; original parity and single-group physical prefixes verified; shared source/model history is accounted separately'}
    write_new(out/'learning'/label/'record.json', record)
    return record
