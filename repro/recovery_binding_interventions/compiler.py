"""Change one binding operation at one source site, preserving the scaffold."""
import ast
import copy

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_binding_learning.compiler import application as binding_application, NONE
from repro.recovery_binding_learning.context import features
from repro.recovery_joint_state.compact import logged
from repro.program_learning.artifacts import read

OPERATIONS = ('keep', 'refresh_xy', 'refresh_z', 'refresh')
_BASELINES = {}


def operations_for(block, statement, binding_index, operation):
    if type(statement) is not int or type(binding_index) is not int or operation not in OPERATIONS:
        raise ValueError('explicit site, canonical binding index and operation required')
    ops = ['keep'] * len(block['context']['private_roots'])
    if block['statement'] == statement:
        if not 0 <= binding_index < len(ops): raise ValueError('binding index outside selected site')
        ops[binding_index] = operation
    return ops


def application(parent, base, ref, *, statement, binding_index, operation):
    # Reuse only an identical compiler input within this process. Every returned
    # variant is copied, checked by the native candidate validator, and bound to
    # its source again below; no simulation or outcome is cached.
    key = digest({'parent': parent, 'base': base, 'ref': ref})
    if key not in _BASELINES:
        _BASELINES[key] = binding_application(parent, base, ref, NONE)
    app = copy.deepcopy(_BASELINES[key])
    baseline = copy.deepcopy(app['program'])
    policy = app.pop('binding_policy'); blocks = policy['blocks']
    selected = [b for b in blocks if b['statement'] == statement]
    if len(selected) != 1: raise ValueError('exactly one existing source site required')
    operations_for(selected[0], statement, binding_index, operation)
    candidate = copy.deepcopy(baseline['candidate'])
    header = ast.parse(candidate['cells'][0]['code'])
    decide = next(n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == 'pl_online_decide')
    decide.args.args.append(ast.arg(arg='experimental_operations'))
    assignments = [n for n in decide.body if isinstance(n, ast.Assign) and len(n.targets) == 1
                   and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'operations']
    if len(assignments) != 1 or ast.unparse(assignments[0].value) != "pl_binding_policy(payload['bindings'], payload['context'])":
        raise ValueError('reviewed policy dispatch changed')
    assignments[0].value = ast.Name(id='experimental_operations', ctx=ast.Load())
    candidate['cells'][0]['code'] = ast.unparse(ast.fix_missing_locations(header))
    pending = iter(blocks); touched = []
    for cell in candidate['cells'][1:]:
        tree = ast.parse(cell['code'])
        for node in tree.body:
            if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name) and node.value.func.id == 'pl_online_decide'):
                block = next(pending)
                ops = operations_for(block, statement, binding_index, operation)
                node.value.args.append(ast.parse(repr(ops), mode='eval').body)
                touched.append({'statement': block['statement'], 'operations': ops})
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
    if next(pending, None) is not None or len(touched) != len(blocks): raise ValueError('incomplete site instrumentation')
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['binding_intervention'] = {'schema': 'single-binding-controlled-intervention-v1',
        'statement': statement, 'binding_index': binding_index, 'operation': operation,
        'blocks': blocks, 'planned_operations': touched, 'no_edit_program_sha256': baseline['sha256'],
        'update_budget': 1, 'source_statements_sha256': policy['source_statements_sha256'],
        'scope': 'Static experimental allocation, not a deployable policy. No edits at other sites; same observations and simple physical recovery as the no-edit scaffold.'}
    return app


def decisions(directory, app):
    plan = app['binding_intervention']; horizon = app['program']['max_episode_steps']
    events = logged(directory, 'BINDING_POLICY_SITE'); snaps = logged(directory, 'MEMORY_PATCH_EVENT')
    blocks = plan['blocks']
    if not events or len(events) != len(snaps) or len(events) > len(blocks): raise ValueError('event coverage differs')
    scale = read(directory/'public_trace.json')[0]['returned']['state']['world_scale']
    used = 0; rows = []
    for event, snap, block in zip(events, snaps, blocks):
        if event['statement'] != block['statement'] or snap['statement'] != block['statement'] or event['used_before'] != used:
            raise ValueError('intervention source order differs')
        payload = features(block['context'], snap['before'], snap['fresh'], step=event['step'], horizon=horizon, scale=scale, used=used)
        ops = operations_for(block, plan['statement'], plan['binding_index'], plan['operation'])
        mapping = dict(zip(block['context']['private_roots'], ops)); selected = sorted(n for n, op in mapping.items() if op != 'keep')
        if event['operations'] != ops or event['trigger'] is not bool(selected) or snap['selected_roots'] != selected:
            raise ValueError('intervention decision differs')
        if selected and (used >= 1 or event['step'] >= horizon): raise ValueError('intervention exceeded update/horizon budget')
        if set(snap['after']) != set(mapping): raise ValueError('written root coverage differs')
        for name, op in mapping.items():
            expected = snap['before'][name]
            if op == 'refresh': expected = snap['fresh'][name]
            elif op in ('refresh_xy', 'refresh_z'):
                if not isinstance(expected, list) or len(expected) != 3: raise ValueError('coordinate intervention requires vector3')
                expected = list(expected)
                for axis in ((0, 1) if op == 'refresh_xy' else (2,)): expected[axis] = snap['fresh'][name][axis]
            if snap['after'][name] != expected: raise ValueError('binding intervention write differs')
        rows.append({'statement': event['statement'], 'step': event['step'], 'operations': ops,
                     'trigger': bool(selected), 'input': payload, 'input_sha256': digest(payload)})
        used += int(bool(selected))
    return rows
