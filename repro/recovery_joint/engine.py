"""Paid native collection and deployment for joint recovery-body studies.

The caller owns the frozen study manifest, budget, generation schedule and
held-out split. This module never makes model calls, retries an execution or
selects a test case from outcomes.
"""
from concurrent.futures import ThreadPoolExecutor

from repro.program_learning.artifacts import read, write_new, digest
from repro.adaptive_monitor.scenarios import ECM
from repro.recovery_search.engine import execute_one
from repro.monitor_factorial.learning import fitness
from scripts.run_monitor_factorial import NONE, FIXED, points
from .compiler import application, body_digest
from .portfolio import compile_portfolio
from .evidence import paired_label, training_contract
from .applicability import fit


def matrix(out, m, cases, label, apps, policy, ledger):
    """Run already compiled applications; originals use no intervention policy."""
    if len({c['id'] for c in cases}) != len(cases):
        raise ValueError('duplicate matrix cases')
    if set(apps) != {c['program'] for c in cases}:
        raise ValueError('application/case coverage differs')
    for pid, app in sorted(apps.items()):
        write_new(out/'applications'/label/f'{pid}.json', app)
    def run_case(c):
        app = apps[c['program']]
        effective = None if app.get('kind') in ('original', 'ecm_original_fallback') else policy
        return c['id'], execute_one(out, m, c, label, app['program'], effective, ledger)
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:
        rows = dict(pool.map(run_case, cases))
    write_new(out/'matrices'/(label+'.json'), rows)
    return rows


def applications(out, cases, base, ref, *, body=None, model=None, fixed_monitor=None, entries=None):
    """Compile all sources before paying for a candidate's first native trial."""
    if (body is None) == (entries is None):
        raise ValueError('exactly one body or learned portfolio required')
    apps = {}
    for pid in sorted({c['program'] for c in cases}):
        parent = read(out/'parents'/f'{pid}.json')
        if parent['task'] in ECM:
            apps[pid] = {'kind': 'ecm_original_fallback', 'program': parent}
        elif entries is not None:
            apps[pid] = compile_portfolio(parent, base, ref, entries,
                                          candidate_id='portfolio_'+digest(entries)[:24])
        else:
            apps[pid] = application(parent, base, ref, body=body,
                                    candidate_id='body_'+body_digest(body)[:24],
                                    model=model, fixed_monitor=fixed_monitor)
    return apps


def probe_plan(out, cases, controls):
    """Cover each reachable eligible point, including remaining budgets < 6."""
    if set(controls) != {c['id'] for c in cases}:
        raise ValueError('training control coverage differs')
    plan = []
    for c in cases:
        all_points = points(out, controls[c['id']])
        if len({p['index'] for p in all_points}) != len(all_points):
            raise ValueError('duplicate native checkpoint')
        for point in sorted(all_points, key=lambda p: p['index']):
            if point['allowed'] and point['remaining'] > 0:
                plan.append({'case': c, 'point': point,
                             'policy': {'kind': 'probe', 'checkpoint': point['index'],
                                        'action': 'check', 'max_model_calls': 0}})
    return plan


def collect_body(out, m, cases, name, body, base, ref, ledger):
    """Collect one body's unconditional fresh-state effects and fit its gate.

    Invalid controls/probes remain in the record and budget. A body with any
    missing or invalid planned evidence is not fitted from a cherry-picked
    remainder. Compilation rejection is recorded before paid native execution.
    """
    if not cases or any(c['split'] != 'development' for c in cases):
        raise ValueError('only the frozen development split can supply fit labels')
    prefix = 'development/'+name
    directory = out/'learning'/name
    write_new(directory/'body.json', {'body': body, 'body_sha256': body_digest(body), 'ref': ref})
    try:
        apps = applications(out, cases, base, ref, body=body, fixed_monitor='True')
        if any(a.get('kind') == 'ecm_original_fallback' for a in apps.values()):
            raise ValueError('body fitting requires the supported PSM interface')
        for app in apps.values():
            training_contract(app, body)
    except (ValueError, SyntaxError, TypeError) as exc:
        record = {'status': 'compilation_rejected', 'body_sha256': body_digest(body),
                  'error_type': type(exc).__name__, 'model': None, 'native_attempts': 0}
        write_new(directory/'record.json', record)
        return record
    controls = matrix(out, m, cases, prefix+'/none', apps, NONE, ledger)
    plan = probe_plan(out, cases, controls)
    write_new(directory/'probe-plan.json', plan)
    def run_probe(job):
        c, point = job['case'], job['point']
        row = execute_one(out, m, c, prefix+f'/probe-{point["index"]}',
                          apps[c['program']]['program'], job['policy'], ledger)
        label, reason = paired_label(out, c, apps[c['program']], body, point, controls[c['id']], row)
        return {'case': c['id'], 'point': point, 'row': row, 'sample': label, 'excluded_reason': reason}
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:
        probes = list(pool.map(run_probe, plan))
    write_new(directory/'probes.json', probes)
    samples = [p['sample'] for p in probes if p['sample'] is not None]
    write_new(directory/'samples.json', samples)
    complete = (all(row['valid'] for row in controls.values()) and bool(samples)
                and len(samples) == len(probes) and all(p['row']['valid'] for p in probes))
    model = fit(samples, body_digest(body), **m['applicability_fit']) if complete else None
    if model is not None:
        write_new(directory/'model.json', model)
    record = {'status': 'fitted' if complete else 'incomplete_training', 'body_sha256': body_digest(body),
              'controls': controls, 'probe_plan_path': (directory/'probe-plan.json').relative_to(out).as_posix(),
              'probes_path': (directory/'probes.json').relative_to(out).as_posix(),
              'samples_path': (directory/'samples.json').relative_to(out).as_posix(),
              'model': model, 'native_attempts': len(controls)+len(probes), 'model_attempts': 0,
              'retained_samples': len(samples), 'excluded_samples': len(probes)-len(samples),
              'positive_samples': sum(s['value'] > 0 for s in samples),
              'scope': 'Single unconditional fresh-state intervention with complete unmonitored source suffix; '
                       'repeated deployment is a separate paid matrix.'}
    write_new(directory/'record.json', record)
    return record


def evaluate(out, m, cases, label, base, ref, ledger, reference, *, body=None,
             model=None, fixed_monitor=None, entries=None):
    """Evaluate a frozen body/gate or portfolio on complete native episodes."""
    apps = applications(out, cases, base, ref, body=body, model=model,
                        fixed_monitor=fixed_monitor, entries=entries)
    rows = matrix(out, m, cases, label, apps, FIXED, ledger)
    result = {'rows': rows, 'score': fitness(rows, reference),
              'scope': 'Complete episodes with repeated fixed checks and the original shared physical horizon.'}
    write_new(out/'evaluations'/(label+'.json'), result)
    return result
