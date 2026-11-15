"""Specialize one fitted monitor at existing native source boundaries.

Only the monitor definition is added before each existing snapshot. Recovery
body, source actions, cell order, physical budgets and transport stay unchanged.
All three representation controls use this same compilation path.
"""
import ast
import copy

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_joint.compiler import application as base_application, body_digest
from repro.recovery_joint.anchored import GUARD
from .representation import continuations, expressions
from .learning import validate, monitor_expression


def application(parent, base, ref, *, body, model, candidate_id):
    validate(model)
    if body_digest(body) != model['body_sha256']:
        raise ValueError('context model belongs to a different recovery body')
    baseline = base['pair']['monitor_expression']
    app = base_application(parent, base, ref, body=body, candidate_id=candidate_id, fixed_monitor=baseline)
    candidate = copy.deepcopy(app['program']['candidate'])
    cells = candidate['cells']
    contexts = continuations(cells)
    header = ast.parse(cells[0]['code'])
    functions = [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == 'pl_monitor']
    if len(functions) != 1:
        raise ValueError('expected one native monitor definition')
    before, after, monitors = [], [], []
    for cell, context in zip(cells[1:], contexts):
        tree = ast.parse(cell['code'])
        before.extend(ast.dump(n, include_attributes=False) for n in tree.body)
        expr = monitor_expression(model, context, baseline)
        values = '['+', '.join(expressions(model['mode'], context))+']'
        monitor = copy.deepcopy(functions[0])
        # Logging uses existing public arguments only; it adds no robot call.
        monitor.body = ast.parse(
            'context_decision = '+expr+'\n'
            'if '+GUARD+':\n'
            "    print('RECOVERY_CONTEXT ' + json.dumps({'values': "+values+
            ", 'baseline_active': bool("+baseline+"), 'decision': context_decision}, sort_keys=True))\n"
            'return context_decision').body
        tree.body.insert(-1, monitor)
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
        actual = ast.parse(cell['code']).body
        if not isinstance(actual[-2], ast.FunctionDef) or actual[-2].name != 'pl_monitor':
            raise ValueError('monitor placement differs')
        after.extend(ast.dump(n, include_attributes=False) for n in actual[:-2]+actual[-1:])
        monitors.append({'context': context, 'expression': expr,
                         'monitor_ast_sha256': digest(ast.dump(actual[-2], include_attributes=False))})
    if before != after:
        raise ValueError('context compilation changed original source statements')
    candidate.pop('candidate_sha256', None)
    candidate = validate_candidate(candidate)
    app['program'] = candidate_program(parent, candidate, ref)
    app['joint_recovery'].update(fixed_monitor=None, applicability_sha256=model['sha256'])
    app['context_selector'] = {
        'mode': model['mode'], 'model_sha256': model['sha256'], 'monitors': monitors,
        'source_statement_sequence_sha256': digest(before), 'observation_cost': 'unchanged fresh check transport',
        'scope': 'Static continuation constants specialize the same learned monitor at existing boundaries. '
                 'No task/seed/program identity is a prediction feature; per-boundary position is audit metadata.'}
    return app
