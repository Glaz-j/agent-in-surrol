"""Paired whole-task effects under an explicitly retained recovery policy.

These labels are intentionally incompatible with frozen v1's unmonitored-suffix
training contract. Native replay/receipt audits remain the enclosing study's job.
"""
import json

from repro.program_learning.artifacts import read, digest
from repro.monitor_factorial.learning import reward
from scripts.run_monitor_factorial import FIXED, points
from scripts.report_monitor_factorial import pair_check


def events(out, row):
    result, point = [], None
    if not row['valid']:
        return result
    directory = (out/row['result_path']).parent
    for message in read(directory/'native_runtime/messages.json'):
        if message.get('role') != 'tool':
            continue
        for line in json.loads(message['content']).get('stdout', '').splitlines():
            if line.startswith('EVOLUTION_CHECKPOINT '):
                point = json.loads(line.split(' ', 1)[1])
            elif line.startswith('EVOLUTION_INTERVENTION '):
                event = json.loads(line.split(' ', 1)[1])
                if point is None or not point['allowed'] or event['action'] != 'check':
                    raise ValueError('fresh eligible checkpoint required')
                result.append({'checkpoint': point['index'], **event})
                point = None
    return result


def paired_label(out, case, control_app, probe_app, control, probe):
    left, right = (app['continuation_probe'] for app in (control_app, probe_app))
    index = left['checkpoint']
    keys = ('schema', 'prefix_policy', 'suffix_policy', 'checkpoint', 'baseline_body_sha256',
            'baseline_monitor', 'source_statements_sha256')
    if (index is None or any(left[k] != right[k] for k in keys)
            or left['replacement_body_sha256'] is not None or right['replacement_body_sha256'] is None):
        raise ValueError('one skipped versus forced-body point under the same continuation required')
    for app, row in ((control_app, control), (probe_app, probe)):
        directory = (out/row['result_path']).parent
        job = read(directory.parent/(directory.name+'-job.json'))
        if (job['program'] != app['program'] or job['policy'] != FIXED
                or job['case']['seed'] != case['seed'] or job['scenario_parameters'] != case['parameters']):
            raise ValueError('paired program, native policy or scenario differs')
        if row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']:
            raise ValueError('native receipt binding differs')
        path = directory/'result.json'
        if row['result'] != (read(path) if path.exists() else None):
            raise ValueError('native result binding differs')
    if not control['valid'] or not probe['valid']:
        return None, 'invalid_execution'
    pair_check(control['result'], probe['result'])
    locations = []
    for row in (control, probe):
        matches = [p for p in points(out, row) if p['index'] == index]
        if len(matches) > 1:
            raise ValueError('duplicate intervention point')
        locations.append(matches[0] if matches else None)
    if locations[0] != locations[1]:
        raise ValueError('paired pre-intervention state or reachability differs')
    point = locations[0]
    if point is None or not point['allowed'] or point['remaining'] <= 0:
        return None, 'checkpoint_unavailable'
    a, b = (read((out/r['result_path']).parent/'actions.json')[:point['step']] for r in (control, probe))
    if a != b:
        raise ValueError('exact physical prefix differs')
    traces = [events(out, row) for row in (control, probe)]
    prefixes = [[e for e in trace if e['checkpoint'] < index] for trace in traces]
    if prefixes[0] != prefixes[1]:
        raise ValueError('prefix recovery decisions differ')
    used = sum(e['repair_invoked'] for e in prefixes[0])
    target = [[e for e in trace if e['checkpoint'] == index] for trace in traces]
    if any(len(group) != 1 for group in target):
        raise ValueError('selected native intervention missing or duplicated')
    skip, forced = (group[0] for group in target)
    if skip['fired'] or skip['repair_invoked'] or skip['steps'] != 0 or not forced['fired']:
        raise ValueError('skip consumed recovery or replacement did not fire')
    if used >= 2:
        if forced['repair_invoked'] or forced['steps']:
            raise ValueError('native repair ceiling violated')
        return None, 'repair_budget_exhausted'
    if not forced['repair_invoked']:
        return None, 'body_not_invoked'
    values = [reward(row) for row in (control, probe)]
    if any(v is None for v in values):
        return None, 'unknown_cost'
    return {
        'schema': 'recovery-policy-relative-label-v1',
        'id': f"{case['id']}/{index}/{right['replacement_body_sha256']}/{right['suffix_policy']}",
        'cluster': case['cluster'], 'features': point['features'], 'value': values[1]-values[0],
        'action': 'check', 'probe_monitor': 'True', 'body_sha256': right['replacement_body_sha256'],
        'prefix_policy': right['prefix_policy'], 'suffix_policy': right['suffix_policy'],
        'continuation_policy': 'policy-relative-'+right['suffix_policy'],
        'baseline_body_sha256': right['baseline_body_sha256'], 'baseline_monitor': right['baseline_monitor'],
        'repair_invocations_before': used, 'body_steps': forced['steps'],
        'control_success': control['result']['success'], 'probe_success': probe['result']['success'],
        'control_result_path': control['result_path'], 'probe_result_path': probe['result_path'],
        'control_program_sha256': control_app['program']['sha256'], 'probe_program_sha256': probe_app['program']['sha256'],
        'physical_prefix_sha256': digest(a), 'checkpoint_sha256': digest(point),
        'evidence_sha256': digest({'control': control['receipt'], 'probe': probe['receipt']})}, None
