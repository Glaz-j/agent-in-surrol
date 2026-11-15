"""Replace one intervention while retaining declared recovery continuation.

Checkpoint indices allocate experiments only. The source statements, action
edits, observations, physical horizon and native two-repair ceiling are fixed.
This module does not alter any frozen single-intervention training artifacts.
"""
import ast
import copy

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_joint.compiler import application as base_application, validate_body, body_digest

POLICIES = ('none', 'simple')


def application(parent, base, ref, *, candidate_id, prefix_policy='simple',
                suffix_policy='simple', checkpoint=None, body=None):
    """Force a fresh-state body or skip at one point; otherwise use the policy.

    body=None at a specified checkpoint means monitor=False, not a no-op body
    with monitor=True: skipping must not consume a native recovery invocation.
    Without a checkpoint, compile the reference rollout using one policy.
    """
    if prefix_policy not in POLICIES or suffix_policy not in POLICIES:
        raise ValueError('unknown prefix or suffix recovery policy')
    if checkpoint is None:
        if body is not None or prefix_policy != suffix_policy:
            raise ValueError('reference rollout requires one policy and no replacement')
    elif type(checkpoint) is not int or checkpoint < 0:
        raise ValueError('nonnegative experimental checkpoint required')
    if body is not None:
        validate_body(body)
    simple_body = base['pair']['repair_body']
    simple_monitor = base['pair']['monitor_expression']
    app = base_application(parent, base, ref, body=simple_body,
                           candidate_id=candidate_id, fixed_monitor=simple_monitor)
    candidate = copy.deepcopy(app['program']['candidate'])
    cells = candidate['cells']
    header = ast.parse(cells[0]['code'])
    definitions = {name: [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == name]
                   for name in ('pl_monitor', 'pl_repair')}
    if any(len(nodes) != 1 for nodes in definitions.values()):
        raise ValueError('expected unique native monitor and recovery definitions')
    indices, before, after, bindings = set(), [], [], []
    for cell in cells[1:]:
        tree = ast.parse(cell['code'])
        snap = tree.body[-1]
        if not (isinstance(snap, ast.Expr) and isinstance(snap.value, ast.Call)
                and isinstance(snap.value.func, ast.Name) and snap.value.func.id == 'ev_snapshot'
                and len(snap.value.args) == 1 and isinstance(snap.value.args[0], ast.Constant)
                and type(snap.value.args[0].value) is int):
            raise ValueError('expected fixed source checkpoint')
        index = snap.value.args[0].value
        if index in indices:
            raise ValueError('duplicate checkpoint')
        indices.add(index)
        before.extend(ast.dump(n, include_attributes=False) for n in tree.body)
        monitor, repair = (copy.deepcopy(definitions[n][0]) for n in ('pl_monitor', 'pl_repair'))
        policy = prefix_policy if checkpoint is None or index < checkpoint else suffix_policy
        if index == checkpoint:
            mode = 'skip' if body is None else 'force_body'
            expression = 'False' if body is None else 'True'
            code = 'return result' if body is None else body
        else:
            mode = policy
            expression = simple_monitor if policy == 'simple' else 'False'
            code = simple_body if policy == 'simple' else 'return result'
        monitor.body = ast.parse('return bool('+expression+')').body
        repair.body = ast.parse(code).body
        tree.body[-1:-1] = [monitor, repair]
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
        nodes = ast.parse(cell['code']).body
        if not all(isinstance(n, ast.FunctionDef) and n.name == name
                   for n, name in zip(nodes[-3:-1], ('pl_monitor', 'pl_repair'))):
            raise ValueError('intervention override placement differs')
        after.extend(ast.dump(n, include_attributes=False) for n in nodes[:-3]+nodes[-1:])
        bindings.append({'checkpoint': index, 'mode': mode, 'body_sha256': body_digest(code),
                         'monitor_ast_sha256': digest(ast.dump(nodes[-3], include_attributes=False)),
                         'body_ast_sha256': digest(ast.dump(nodes[-2], include_attributes=False))})
    if (checkpoint is not None and checkpoint not in indices) or before != after:
        raise ValueError('unknown checkpoint or changed source continuation')
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app.pop('joint_recovery')
    app['continuation_probe'] = {
        'schema': 'recovery-policy-relative-probe-v1',
        'prefix_policy': prefix_policy, 'suffix_policy': suffix_policy,
        'checkpoint': checkpoint, 'replacement_body_sha256': body_digest(body) if body is not None else None,
        'baseline_body_sha256': body_digest(simple_body), 'baseline_monitor': simple_monitor,
        'bindings': bindings, 'source_statements_sha256': digest(before),
        'scope': 'Experimental checkpoint allocation, never a deployed selector input. '
                 'Fresh checks at all eligible boundaries, exact source continuation, '
                 'unchanged two-repair ceiling; skip does not consume an invocation.'}
    return app
