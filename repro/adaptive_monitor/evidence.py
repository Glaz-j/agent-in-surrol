"""Public alarm/escalation evidence, including charged online model attempts."""
import json
from pathlib import Path
from repro.program_learning.artifacts import read


def alarms(directory):
    directory = Path(directory)
    summary = read(directory/'allocation-summary.json')
    messages = read(directory/'native_runtime/messages.json')
    calls = {}
    events = []
    unknown = 0
    for message in messages:
        if message.get('role') == 'assistant':
            for call in message.get('tool_calls', []):
                function = call['function']
                if function['name'] != 'python': continue
                code = json.loads(function['arguments']).get('code', '')
                if code.startswith('ev_intervene('): calls[call['id']] = 'monitor'
                if code.startswith('def ev_model_repair():'): calls[call['id']] = 'model'
        if message.get('role') != 'tool': continue
        payload = json.loads(message['content'])
        emitted = []
        for line in payload.get('stdout', '').splitlines():
            if line.startswith('EVOLUTION_INTERVENTION '):
                e = json.loads(line[len('EVOLUTION_INTERVENTION '):])
                if e['action'] == 'model':
                    if set(e) != {'action', 'steps'}: raise ValueError('model intervention fields differ')
                elif (set(e) != {'action', 'fired', 'repair_invoked', 'steps'}
                      or e['action'] not in ('check', 'refresh', 'repair')
                      or type(e['fired']) is not bool or type(e['repair_invoked']) is not bool):
                    raise ValueError('monitor intervention fields differ')
                if type(e['steps']) is not int or e['steps'] < 0: raise ValueError('intervention clock differs')
                emitted.append(e)
        if message.get('tool_call_id') in calls:
            if not emitted and payload.get('episode_finished'):
                unknown += int(calls[message['tool_call_id']] == 'monitor')
            elif len(emitted) != 1: raise ValueError('missing or duplicated intervention result')
        elif emitted: raise ValueError('intervention event outside an intervention call')
        events.extend(emitted)
    actual_checks = sum(e['action'] != 'model' for e in events)
    expected_checks = sum(summary['interventions'][k] for k in ('check', 'refresh', 'repair'))
    if actual_checks + unknown != expected_checks: raise ValueError('monitor decision/output coverage differs')
    return {'events': events, 'unknown_monitor_results': unknown,
            'raised_alarms': sum(e.get('fired', False) for e in events),
            'repair_invocations': sum(e.get('repair_invoked', False) for e in events),
            'requested_escalations': summary['interventions']['repair'] + summary['interventions']['model'],
            'model_attempts': summary['model_calls']}


def silent_failure(row, evidence):
    if not row['valid']: return None
    if evidence.get('invalid_evidence'): return None
    if row['result']['success']: return False
    if evidence['raised_alarms'] or evidence['requested_escalations']: return False
    if evidence['unknown_monitor_results']: return None
    return True


def pair_value(control, monitored, evidence):
    if not control['valid'] or not monitored['valid']:
        return {'valid': False, 'score': None, 'cost': None, 'reason': 'invalid_native_execution'}
    if evidence.get('invalid_evidence'):
        return {'valid': False, 'score': None, 'cost': None, 'reason': 'invalid_monitor_evidence'}
    a, b = control['result'], monitored['result']
    if any(r.get('unknown_model_costs', 0) or row.get('model_wall_s') is None
           for row, r in ((control, a), (monitored, b))):
        return {'valid': False, 'score': None, 'cost': None, 'reason': 'unknown_model_cost'}
    resource_cost = sum(r['env_steps']+2*r['public_state_queries']+.001*r['model_tokens']+.1*row['model_wall_s']
                        for row, r in ((control, a), (monitored, b)))
    silent = silent_failure(monitored, evidence)
    if silent is None:
        return {'valid': False, 'score': None, 'cost': max(1, resource_cost), 'reason': 'unknown_monitor_output'}
    harmful = bool(a['success'] and not b['success'])
    responded_failure = bool(not b['success'] and not silent)
    unnecessary = bool(a['success'] and b['success'] and
                       (evidence['repair_invocations'] or evidence['model_attempts']))
    return {'valid': True, 'score': 2.*silent + 2.*harmful + .5*responded_failure + .25*unnecessary,
            'cost': max(1, resource_cost), 'physical_steps': a['env_steps']+b['env_steps'], 'silent_failure': silent,
            'harmful_intervention': harmful, 'responded_failure': responded_failure,
            'unnecessary_intervention_for_completion': unnecessary,
            'control_success': bool(a['success']), 'monitored_success': bool(b['success']),
            'query_overhead': max(0, b['public_state_queries']-a['public_state_queries']),
            'scope': 'episode-level silent failure means no raised alarm or requested repair/model escalation; not event-level false-positive ground truth'}


def observed_alarms(directory):
    try: return alarms(directory)
    except (ValueError, KeyError, TypeError) as exc:
        return {'invalid_evidence': type(exc).__name__, 'scope': 'paid execution retained; no alarm label inferred'}


def risk_summary(out, rows):
    values = []
    for row in rows.values():
        if not row['valid']: values.append(None)
        else:
            d = (Path(out)/row['result_path']).parent
            if not (d/'allocation-summary.json').exists(): values.append(not row['result']['success'])
            else: values.append(silent_failure(row, observed_alarms(d)))
    return {'episodes': len(values), 'silent_failures': sum(v is True for v in values),
            'unknown': sum(v is None for v in values),
            'scope': 'empirical episode-level silence, not a safety certificate'}
