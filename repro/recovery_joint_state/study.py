"""Frozen diagnostic choices, event parsing and paired pre-commit evidence."""
import ast
import json
import math

from repro.program_learning.analysis import python_cells, root_name
from repro.program_learning.artifacts import read, digest
from repro.recovery_joint_state.compiler import application, sites
from repro.recovery_memory.compiler import application as memory_application
from repro.recovery_rebinding.compiler import plan

ARMS = ('none_skip', 'partial_skip', 'full_skip', 'none_force', 'partial_force', 'full_force')
POSITION_FIELDS = ('grasp_point', 'object_pos', 'tip_pos', 'place_point', 'desired_goal')


def direct_positions(parent, site):
    """A fixed syntactic comparator, not inferred intent or learned semantics."""
    statements = [n for c in python_cells(parent['responses']) for n in ast.parse(c['code']).body]
    last = {}
    for i in site['recipes']:
        node = statements[i]
        last[root_name(node.targets[0])] = node
    selected = []
    for name, node in last.items():
        if not isinstance(node.targets[0], ast.Name):
            continue
        value = node.value
        if isinstance(value, ast.Call):
            f = value.func
            array = (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                     and f.value.id == 'np' and f.attr in ('array', 'copy'))
            sequence = isinstance(f, ast.Name) and f.id in ('list', 'tuple')
            if (array or sequence) and len(value.args) == 1:
                value = value.args[0]
        if isinstance(value, ast.Attribute) and value.attr in POSITION_FIELDS:
            source = value.value
            observed = isinstance(source, ast.Name) and source.id in last and isinstance(last[source.id].value, ast.Call)
            call = last[source.id].value if observed else source
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                    and isinstance(call.func.value, ast.Name) and call.func.value.id == 'robo'
                    and call.func.attr == 'state'):
                selected.append(name)
    return sorted(selected)


def logged(directory, prefix):
    result = []
    for message in read(directory/'native_runtime/messages.json'):
        if message.get('role') != 'tool': continue
        for line in json.loads(message['content']).get('stdout', '').splitlines():
            if line.startswith(prefix+' '): result.append(json.loads(line.split(' ', 1)[1]))
    return result


def trace(directory):
    return [{k:v for k,v in e.items() if k != 'wall_s'} for e in read(directory/'public_trace.json')]


def choose(directory, parent, threshold_m):
    public = trace(directory)
    scale = public[0]['returned']['state']['world_scale']
    if not isinstance(scale, (int, float)) or not math.isfinite(scale) or scale <= 0:
        raise ValueError('positive public world scale required')
    eligible = {s['statement']: s for s in sites(parent)}
    candidates = []
    for event in logged(directory, 'JOINT_STATE_SITE'):
        site = eligible.get(event['statement'])
        if site is None: continue
        mask = direct_positions(parent, site)
        reason = None
        if not mask or len(mask) == len(site['refreshed_bindings']): reason = 'no_proper_partial_mask'
        if event['step'] >= parent['max_episode_steps'] or event['repair_invocations_before'] >= 2:
            reason = 'no_remaining_intervention_budget'
        distances = {}
        for name in mask:
            a, b = event['before'][name], event['fresh'][name]
            if (not isinstance(a, list) or not isinstance(b, list) or len(a) != 3 or len(b) != 3
                    or any(type(v) not in (int, float) or not math.isfinite(v) for v in a+b)):
                raise ValueError('direct position must be a finite three-vector')
            distances[name] = math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))/scale
        if max(distances.values(), default=0.) < threshold_m and reason is None:
            reason = 'below_frozen_discrepancy_threshold'
        # A unique original move at this step gives an unambiguous trace cursor.
        # Use only public pre-call step, never final outcomes or hidden state.
        indices = [i for i,e in enumerate(public) if e['name'] == 'move_to'
                   and e['before'][0]['step'] == event['step']]
        if len(indices) != 1 and reason is None: reason = 'ambiguous_public_trace_cursor'
        row = {'site': event, 'partial_roots': mask, 'full_roots': site['refreshed_bindings'],
               'displacements_m': distances, 'public_call_index': indices[0] if len(indices) == 1 else None,
               'unavailable_reason': reason}
        candidates.append(row)
    selected = next((r for r in candidates if r['unavailable_reason'] is None), None)
    return {'selected': selected, 'candidates': candidates,
            'selection': 'First source single-arm site with a proper direct-position mask, >=1mm discrepancy and available budget; no outcome labels.'}


def reference_app(parent, base, ref, arm):
    if arm == 'references': return application(parent, base, ref)
    if arm != 'plain': raise ValueError('unknown reference arm')
    edits = [{'statement': m['statement'], 'selected_roots': []}
             for m in plan(parent['responses'])['motions'] if m['recipes']]
    return memory_application(parent, base, ref, edits, endpoint=True)


def probe_app(parent, base, ref, selection, arm):
    mask, physical = arm.split('_')
    if arm not in ARMS: raise ValueError('unknown factorial arm')
    roots = {'none': [], 'partial': selection['partial_roots'], 'full': selection['full_roots']}[mask]
    return application(parent, base, ref, statement=selection['site']['statement'], selected_roots=roots,
                       body=base['pair']['repair_body'] if physical == 'force' else None)


def precommit(directory, selected):
    site = selected['site']
    events = logged(directory, 'JOINT_STATE_SITE')
    matching = [e for e in events if e['statement'] == site['statement']]
    if len(matching) != 1: raise ValueError('selected pre-commit boundary missing or repeated')
    cursor = selected['public_call_index']
    public = trace(directory)
    if cursor >= len(public) or public[cursor]['name'] != 'move_to':
        raise ValueError('selected original move missing')
    # Exclude the current call's arguments/return: treatment may change its
    # target and continuation. Include its complete host state before action.
    return {'site': matching[0], 'prior_sites': [e for e in events if e['statement'] < site['statement']],
            'public_prefix': public[:cursor], 'host_before': public[cursor]['before'],
            'physical_prefix': read(directory/'actions.json')[:site['step']],
            'prior_monitors': [e for e in logged(directory, 'MONITOR_EVENT') if e['index'] < site['checkpoint']]}


def summarize(rows):
    return {'cases': len(rows), 'valid': sum(r['valid'] for r in rows.values()),
            'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
            'steps': sum((r['result'] or {}).get('env_steps', 0) for r in rows.values()),
            'queries': sum((r['result'] or {}).get('public_state_queries', 0) for r in rows.values())}


def contrast(left, right):
    if set(left) != set(right): raise ValueError('paired case sets differ')
    if not all(r['valid'] for r in [*left.values(), *right.values()]):
        return {'complete_valid': False, 'gains': None, 'regressions': None}
    return {'complete_valid': True,
            'gains': [k for k in left if not left[k]['result']['success'] and right[k]['result']['success']],
            'regressions': [k for k in left if left[k]['result']['success'] and not right[k]['result']['success']],
            'left': summarize(left), 'right': summarize(right)}
