"""Distinguish actual monitor alarms from merely paying for a check."""
import json
from pathlib import Path

from repro.program_learning.artifacts import read


def intervention_events(directory):
    rows = []
    messages = read(Path(directory) / 'native_runtime/messages.json')
    intervention_ids = set()
    for message in messages:
        if message.get('role') == 'assistant':
            for call in message.get('tool_calls', []):
                function = call['function']
                if function['name'] == 'python':
                    code = json.loads(function['arguments']).get('code', '')
                    if code.startswith('ev_intervene('):
                        intervention_ids.add(call['id'])
        if message.get('role') != 'tool':
            continue
        payload = json.loads(message['content'])
        emitted = 0
        for line in payload.get('stdout', '').splitlines():
            if not line.startswith('EVOLUTION_INTERVENTION '):
                continue
            event = json.loads(line[len('EVOLUTION_INTERVENTION '):])
            if (set(event) != {'action', 'fired', 'repair_invoked', 'steps'}
                    or event['action'] not in ('check', 'refresh', 'repair')
                    or type(event['fired']) is not bool or type(event['repair_invoked']) is not bool
                    or type(event['steps']) is not int or event['steps'] < 0
                    or (event['repair_invoked'] and not event['fired'])):
                raise ValueError('invalid monitor intervention event')
            rows.append(event)
            emitted += 1
        if (not emitted and message.get('tool_call_id') in intervention_ids
                and isinstance(payload.get('episode_finished'), str) and payload['episode_finished']):
            rows.append({'action': 'terminal_intervention', 'fired': None, 'repair_invoked': None,
                         'steps': None, 'terminal_reason': payload['episode_finished']})
    summary = read(Path(directory) / 'allocation-summary.json')
    if len(rows) != sum(summary['interventions'][a] for a in ('check', 'refresh', 'repair')):
        raise ValueError('missing or duplicated intervention output')
    return rows


def paired_evidence(control, monitored, events):
    if not control['valid'] or not monitored['valid']:
        return {'valid': False, 'score': None, 'cost': None, 'reason': 'invalid_native_execution'}
    a, b = control['result'], monitored['result']
    if any(e['fired'] is None for e in events):
        return {'valid': False, 'score': None, 'cost': max(1, a['env_steps'] + b['env_steps']),
                'reason': 'native_terminal_interrupted_monitor_output',
                'control_success': bool(a['success']), 'monitored_success': bool(b['success'])}
    alarms = sum(e['fired'] for e in events)
    repairs = sum(e['repair_invoked'] for e in events)
    missed = not b['success'] and alarms == 0
    harmful = a['success'] and not b['success']
    uncorrected = not b['success'] and alarms > 0
    unnecessary = a['success'] and b['success'] and repairs > 0
    query_overhead = max(0, b['public_state_queries'] - a['public_state_queries'])
    # Success without intervention establishes that repair was unnecessary for
    # binary completion in this paired trial, not that every alarm was false.
    score = 2 * int(missed) + 2 * int(harmful) + .5 * int(uncorrected) + .25 * int(unnecessary)
    return {'valid': True, 'score': float(score), 'cost': max(1, a['env_steps'] + b['env_steps']),
            'missed_failure': bool(missed), 'harmful_intervention': bool(harmful),
            'uncorrected_alarm': bool(uncorrected), 'unnecessary_repair_for_completion': bool(unnecessary),
            'alarms': alarms, 'repair_invocations': repairs, 'query_overhead': query_overhead,
            'control_success': bool(a['success']), 'monitored_success': bool(b['success']),
            'scope': 'paired episode-level evidence; no claim of temporal event-level false-positive labels'}
