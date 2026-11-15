"""Assign unchanged recovery bodies to prespecified experimental checkpoints.

Checkpoint indices are experiment allocation, not learned policy features.
The native fixed-check transport, original statements, horizon and two-repair
ceiling remain unchanged. All arms use the same per-boundary observations.
"""
import ast
import copy

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_joint.compiler import application as base_application, validate_body, body_digest


def application(parent, base, ref, schedule, *, candidate_id):
    if (not isinstance(schedule, dict) or len(schedule) > 2
            or any(type(k) is not int or k < 0 for k in schedule)):
        raise ValueError('at most two explicit nonnegative diagnostic checkpoints required')
    for body in schedule.values():
        validate_body(body)
    app = base_application(parent, base, ref, body='return result', candidate_id=candidate_id, fixed_monitor='False')
    candidate = copy.deepcopy(app['program']['candidate'])
    cells = candidate['cells']
    header = ast.parse(cells[0]['code'])
    definitions = {name: [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == name]
                   for name in ('pl_monitor', 'pl_repair')}
    if any(len(group) != 1 for group in definitions.values()):
        raise ValueError('expected native monitor and recovery definitions')
    indices, before, after, bindings = set(), [], [], []
    for cell in cells[1:]:
        tree = ast.parse(cell['code'])
        snap = tree.body[-1]
        if not (isinstance(snap, ast.Expr) and isinstance(snap.value, ast.Call)
                and isinstance(snap.value.func, ast.Name) and snap.value.func.id == 'ev_snapshot'
                and len(snap.value.args) == 1 and isinstance(snap.value.args[0], ast.Constant)
                and type(snap.value.args[0].value) is int):
            raise ValueError('expected a fixed source checkpoint')
        index = snap.value.args[0].value
        if index in indices:
            raise ValueError('duplicate checkpoint')
        indices.add(index)
        before.extend(ast.dump(n, include_attributes=False) for n in tree.body)
        monitor, repair = (copy.deepcopy(definitions[n][0]) for n in ('pl_monitor', 'pl_repair'))
        monitor.body = ast.parse('return '+str(index in schedule)).body
        body = schedule.get(index, 'return result')
        repair.body = ast.parse(body).body
        tree.body[-1:-1] = [monitor, repair]
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
        nodes = ast.parse(cell['code']).body
        if not all(isinstance(n, ast.FunctionDef) and n.name == name
                   for n, name in zip(nodes[-3:-1], ('pl_monitor', 'pl_repair'))):
            raise ValueError('diagnostic override placement differs')
        after.extend(ast.dump(n, include_attributes=False) for n in nodes[:-3]+nodes[-1:])
        bindings.append({'checkpoint': index, 'scheduled': index in schedule, 'body_sha256': body_digest(body),
                         'monitor_ast_sha256': digest(ast.dump(nodes[-3], include_attributes=False)),
                         'body_ast_sha256': digest(ast.dump(nodes[-2], include_attributes=False))})
    if not set(schedule) <= indices or before != after:
        raise ValueError('unknown checkpoint or changed source continuation')
    candidate.pop('candidate_sha256', None)
    candidate = validate_candidate(candidate)
    app['program'] = candidate_program(parent, candidate, ref)
    app.pop('joint_recovery')
    app['sequential_probe'] = {'schedule': {str(k): body_digest(v) for k, v in sorted(schedule.items())},
        'bindings': bindings, 'source_statements_sha256': digest(before),
        'scope': 'Prespecified development intervention allocation, not a deployable learned selector. '
                 'Shared fresh checks at all eligible boundaries; unchanged native two-repair ceiling.'}
    return app
