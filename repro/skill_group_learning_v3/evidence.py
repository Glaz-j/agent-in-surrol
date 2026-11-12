"""Paired group-version evidence and measurable structural search objectives."""
from collections import Counter
import json
import math
import zlib

from repro.program_learning.artifacts import read, digest, sha
from repro.program_learning.analysis import python_cells
from repro.monitor_factorial.learning import reward, fitness
from scripts.run_skill_groups_preflight import events
from scripts.run_monitor_factorial import pair_check


def group_events(out, row):
    if not row['valid']: return None
    value = events((out/row['result_path']).parent)
    entries = value['entry']
    if [e['index'] for e in entries] != list(range(len(entries))): raise ValueError('group entry clock differs')
    by_index = {e['index']: e for e in entries}
    for entry in entries:
        features = entry['features']
        if features is not None and (len(features) != 16 or any(not math.isfinite(x) for x in features)):
            raise ValueError('group observation dimensions or finiteness')
    for dispatch in value['dispatch']:
        if dispatch['index'] not in by_index or dispatch['version'] != by_index[dispatch['index']]['version']:
            raise ValueError('group version changed within an invocation')
        if type(dispatch['applied']) is not bool: raise ValueError('group body application label')
    attempts = Counter((e['index'], e['version'], e['method']) for e in value['dispatch'] if e['applied'])
    returned = Counter((e['index'], e['version'], e['method']) for e in value['return'])
    if any(count > attempts[key] for key, count in returned.items()): raise ValueError('group body return without a dispatch')
    return value


def select_points(value, cap=2):
    if value is None: return []
    if type(cap) is not int or cap < 1: raise ValueError('positive group probe cap')
    choices = [e for e in value['entry'] if e['features'] is not None and e['features'][1] >= .12]
    if not choices: return []
    selected = [choices[0]]
    while len(selected) < min(cap, len(choices)):
        remaining = [e for e in choices if e not in selected]
        selected.append(max(remaining, key=lambda e: (min(abs(e['index']-p['index']) for p in selected), -e['index'])))
    return sorted(selected, key=lambda e: e['index'])


def paired_sample(out, case, version, point, control, probe, label):
    if not control['valid'] or not probe['valid']: return None, 'invalid_native_execution'
    pair_check(control['result'], probe['result'])
    reference = group_events(out, control)
    tested = group_events(out, probe)
    index = point['index']
    ref_points = [e for e in reference['entry'] if e['index'] == index]
    probe_points = [e for e in tested['entry'] if e['index'] == index]
    if ref_points != [point] or len(probe_points) != 1: raise ValueError('paired group not reached exactly once')
    actual = probe_points[0]
    if actual['version'] != version['id']: return None, 'version_not_selected'
    if {k: v for k, v in actual.items() if k != 'version'} != {k: v for k, v in point.items() if k != 'version'}:
        raise ValueError('pre-intervention group observation differs')
    if point['version'] != 'original': raise ValueError('group reference must be unchanged behavior')
    left = read((out/control['result_path']).parent/'actions.json')
    right = read((out/probe['result_path']).parent/'actions.json')
    step = point['step']
    if type(step) is not int or step < 0 or len(left) < step or len(right) < step: raise ValueError('invalid group intervention clock')
    if [a['applied'] for a in left[:step]] != [a['applied'] for a in right[:step]]:
        raise ValueError('paired physical prefix differs')
    if any(e['version'] != 'original' for e in tested['entry'] if e['index'] != index):
        raise ValueError('probe changes more than one group')
    a, b = reward(control), reward(probe)
    if a is None or b is None: return None, 'unknown_cost'
    dispatches = [e for e in tested['dispatch'] if e['index'] == index]
    returns = [e for e in tested['return'] if e['index'] == index]
    c, p = control['result'], probe['result']
    return {'id': f'{label}/{case["id"]}/{index}/{version["id"]}', 'version': version['id'], 'scope': version['scope'],
        'cluster': case['cluster'], 'features': point['features'], 'value': b-a,
        'reference_success': bool(c['success']), 'candidate_success': bool(p['success']),
        'step_difference': p['env_steps']-c['env_steps'], 'query_difference': p['public_state_queries']-c['public_state_queries'],
        'source_action_calls_in_group': len(dispatches), 'body_attempts': sum(e['applied'] for e in dispatches), 'body_returns': len(returns),
        'evidence_sha256': digest({'control': control['receipt'], 'probe': probe['receipt']}),
        'control_result_path': control['result_path'], 'probe_result_path': probe['result_path'],
        'scope_note': 'single group intervention followed by full native continuation; repeated scene probes remain one scene cluster'}, None


def structure_metrics(applications, samples):
    """Explicit surrogates, not proofs of semantic abstraction or generality."""
    groups, interfaces, program_counts = 0, Counter(), Counter()
    description_bytes = 0
    for app in applications.values():
        graph = app.get('graph')
        if not graph: continue
        groups += graph['static_groups']
        interfaces.update(g['key'] for g in graph['groups'])
        program_counts.update(set(g['key'] for g in graph['groups']))
        source = '\n\n'.join(c['code'] for c in python_cells(app['program']['responses']))
        description_bytes += len(zlib.compress(source.encode('utf-8'), level=9))
    improved = {s['control_result_path'] for s in samples if s['value'] > 0 and s['body_attempts'] > 0}
    return {'static_groups': groups, 'unique_group_interfaces': len(interfaces),
        'repeated_group_sites': sum(max(0, n-1) for n in interfaces.values()),
        'interfaces_shared_across_programs': sum(n > 1 for n in program_counts.values()),
        'compressed_native_source_bytes': description_bytes,
        'paired_improved_control_episodes': len(improved),
        'probed_source_action_calls': sum(s['source_action_calls_in_group'] for s in samples),
        'probed_body_attempts': sum(s['body_attempts'] for s in samples),
        'probed_body_returns': sum(s['body_returns'] for s in samples),
        'scope': 'compressed emitted code is a description-length surrogate; repeated interfaces indicate structural reuse, not successful transfer; locality counts source calls within tested groups'}


def select_candidate(rows_by_candidate, reference, metrics, validation_costs):
    if set(rows_by_candidate) != set(metrics) or set(metrics) != set(validation_costs): raise ValueError('candidate objective coverage differs')
    scores = {k: fitness(rows, reference) for k, rows in rows_by_candidate.items()}
    eligible = [k for k, score in scores.items() if score['eligible'] and type(validation_costs[k]) in (int, float)
                and math.isfinite(validation_costs[k]) and validation_costs[k] >= 0]
    # Primary ordering remains independently evaluated native behavior and its
    # cost. Structural criteria can never compensate for a lost success here.
    selected = min(eligible, key=lambda k: (-scores[k]['successes'], scores[k]['regressions'], -scores[k]['utility'],
        -metrics[k]['paired_improved_control_episodes'], -metrics[k]['interfaces_shared_across_programs'],
        metrics[k]['probed_source_action_calls'], metrics[k]['compressed_native_source_bytes'], validation_costs[k], k)) if eligible else None
    return {'selected': selected, 'scores': scores, 'structure_metrics': metrics, 'validation_resource_units': validation_costs,
        'ordering': 'native successes, regressions, runtime utility, verified episode reuse, shared interfaces, affected source calls, compressed code bytes, paid validation cost, lexical id'}


def public_feedback(out, cases, rows, *, limit=3, chars=2400):
    """Only declared development cases and their on-disk execution evidence."""
    if any(c['split'] != 'development' for c in cases): raise ValueError('feedback excludes selection/calibration/evaluation outcomes')
    out = out.resolve()
    manifest = read(out/'manifest.json')
    allowed = {c['id']: c for c in manifest['cases'] if c['split'] == 'development'}
    if any(c['id'] not in allowed or allowed[c['id']] != c for c in cases): raise ValueError('case is not a frozen development input')
    if set(rows) != {c['id'] for c in cases}: raise ValueError('feedback case coverage differs')
    ordered = sorted(rows, key=lambda cid: (bool(rows[cid]['valid'] and rows[cid]['result']['success']), cid))[:limit]
    result = []
    for cid in ordered:
        row = rows[cid]
        item = {'valid': row['valid'], 'native_success': bool(row['valid'] and row['result']['success'])}
        if row.get('result_path'):
            d = (out/row['result_path']).resolve().parent
            if not d.is_relative_to((out/'development').resolve()): raise ValueError('feedback path is outside development executions')
            if row.get('result') is not None:
                if read(d/'result.json') != row['result'] or sha(d/'result.json') != row['receipt']['result_sha256']:
                    raise ValueError('feedback result differs from paid evidence')
                if row['result']['seed'] != allowed[cid]['seed'] or row['result']['id'] != d.relative_to(out).as_posix() or d.name != cid:
                    raise ValueError('feedback scene identity differs')
                parent = read(out/'parents'/f'{allowed[cid]["program"]}.json')
                if any(row['result'][key] != parent[key] for key in ('task', 'source', 'source_policy_sha256', 'max_episode_steps')):
                    raise ValueError('feedback source program identity differs')
                job_path = d.parent/(d.name+'-job.json')
                job = read(job_path)
                if sha(job_path) != row['receipt']['job_sha256'] or job['manifest_sha256'] != manifest['sha256']:
                    raise ValueError('feedback execution claim differs')
                if job['program'] != read(d/'program.json') or job['program']['sha256'] != row['result']['program_sha256']:
                    raise ValueError('feedback executed program differs')
            if (d/'native_runtime/messages.json').exists():
                messages = read(d/'native_runtime/messages.json')
                outputs = [m['content'] for m in messages if m.get('role') == 'tool']
                item.update(public_feedback=[s[:chars//2]+s[-chars//2:] if len(s) > chars else s for s in outputs[-2:]], truncated=True)
            if (d/'program.json').exists(): item['executed_source'] = [c['code'] for c in python_cells(read(d/'program.json')['responses'])]
        result.append(item)
    return result
