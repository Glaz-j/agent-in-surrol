"""Track current binding values through a supported straight-line continuation.

This computes explicit may-dependencies, not necessary recovery conditions.
It does not execute source code, infer intent, or predict robot transitions.
Unknown control flow, mutation and helper calls stop the inspected prefix.
The policy-facing features exclude source names, locations and numeric geometry.
"""
import ast

from repro.program_learning.analysis import ACTUATE, names, python_cells
from repro.program_learning.artifacts import digest

PURE_BUILTINS = frozenset(('float', 'int', 'bool', 'list', 'tuple', 'abs', 'min', 'max', 'len', 'round'))
PURE_NUMPY = frozenset(('array', 'asarray', 'copy', 'clip', 'minimum', 'maximum', 'sqrt', 'sin', 'cos'))
PURE_MATH = frozenset(('sin', 'cos', 'sqrt', 'atan2', 'radians', 'degrees'))
MODULES = frozenset(('np', 'math', 'robo'))


class Unsupported(ValueError):
    pass


def union(values):
    return frozenset().union(*values)


def robot_call(call):
    return (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
            and isinstance(call.func.value, ast.Name) and call.func.value.id == 'robo')


def dependencies(node, env, events=None):
    if isinstance(node, ast.Constant):
        return frozenset()
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise Unsupported('unresolved_name')
        return env[node.id]
    if isinstance(node, ast.Attribute):
        if node.attr.startswith('_'):
            raise Unsupported('private_attribute')
        if isinstance(node.value, ast.Name) and node.value.id in ('np', 'math'):
            if node.attr not in ('pi', 'e'):
                raise Unsupported('unknown_module_attribute')
            return frozenset()
        return dependencies(node.value, env, events)
    if isinstance(node, (ast.List, ast.Tuple)):
        return union(dependencies(x, env, events) for x in node.elts)
    if isinstance(node, ast.Subscript):
        if not isinstance(node.slice, ast.Constant) or type(node.slice.value) is not int:
            raise Unsupported('dynamic_or_slice_index')
        return dependencies(node.value, env, events)
    if isinstance(node, ast.BinOp):
        return dependencies(node.left, env, events) | dependencies(node.right, env, events)
    if isinstance(node, ast.UnaryOp):
        return dependencies(node.operand, env, events)
    if isinstance(node, ast.Compare):
        if len(node.comparators) > 1:
            raise Unsupported('short_circuit_comparison')
        return union(dependencies(x, env, events) for x in [node.left, *node.comparators])
    if isinstance(node, (ast.BoolOp, ast.IfExp)):
        raise Unsupported('conditional_expression')
    if isinstance(node, ast.Call):
        if any(k.arg is None for k in node.keywords) or any(isinstance(a, ast.Starred) for a in node.args):
            raise Unsupported('dynamic_call_arguments')
        f = node.func
        if robot_call(node):
            if f.attr not in ACTUATE | {'state'}:
                raise Unsupported('unknown_robot_call')
            event = operation(node, env, events)
            if events is not None:
                events.append(event)
            return union(frozenset(v) for v in event['argument_binding_dependencies'].values())
        receiver = frozenset()
        allowed_call = isinstance(f, ast.Name) and f.id in PURE_BUILTINS
        if isinstance(f, ast.Attribute):
            allowed = {'np': PURE_NUMPY, 'math': PURE_MATH}
            if isinstance(f.value, ast.Name) and f.value.id in allowed:
                allowed_call = f.attr in allowed[f.value.id]
            elif f.attr in ('copy', 'tolist') and not node.args and not node.keywords:
                # Python evaluates a method receiver before its arguments.
                receiver = dependencies(f.value, env, events)
                allowed_call = True
        if not allowed_call:
            raise Unsupported('unknown_helper_call')
        return receiver | union(dependencies(x, env, events) for x in [*node.args, *[k.value for k in node.keywords]])
    raise Unsupported('unsupported_expression')


def operation(call, env, events=None):
    if any(k.arg is None for k in call.keywords) or any(isinstance(a, ast.Starred) for a in call.args):
        raise Unsupported('dynamic_call_arguments')
    method = call.func.attr
    slots = {'move_to': ('xyz', 'gripper'),
             'move_to_both': ('xyz0', 'gripper0', 'xyz1', 'gripper1'),
             'set_gripper': ('close',), 'state': ('arm',)}.get(method, ())
    arguments = {}
    values = {}
    for i, arg in enumerate(call.args):
        values[slots[i] if i < len(slots) else 'positional_'+str(i)] = arg
    for kw in call.keywords:
        if kw.arg in values:
            raise Unsupported('duplicate_argument')
        values[kw.arg] = kw.value
    if method == 'set_gripper' and 'close' not in values:
        values['close'] = ast.Constant(True)
    commands = {}
    for key, value in values.items():
        # Preserve direct coordinate roles without inventing a decomposition
        # for a vector-valued expression. Dependencies survive temporary copies.
        if key in ('xyz', 'xyz0', 'xyz1') and isinstance(value, (ast.List, ast.Tuple)) and len(value.elts) == 3:
            for axis, coordinate in zip(('x', 'y', 'z'), value.elts):
                arguments[key+'_'+axis] = sorted(dependencies(coordinate, env, events))
        else:
            arguments[key] = sorted(dependencies(value, env, events))
        if key in ('gripper', 'gripper0', 'gripper1', 'close'):
            try:
                literal = ast.literal_eval(value)
            except (ValueError, TypeError):
                literal = None
            if key == 'close':
                commands[key] = ('close' if literal else 'open') if type(literal) is bool else 'dynamic'
            else:
                commands[key] = ('positive' if literal > 0 else 'nonpositive') if type(literal) in (int, float) else 'dynamic'
    arm = {'kind': 'unknown'}
    if method == 'move_to_both':
        arm = {'kind': 'both'}
    elif method in ('move_to', 'set_gripper', 'state'):
        expr = values.get('arm', ast.Constant(0))
        arm = ({'kind': 'literal', 'value': expr.value}
               if isinstance(expr, ast.Constant) and type(expr.value) is int and expr.value in (0, 1)
               else {'kind': 'dynamic'})
    cap = None
    if method in ('move_to', 'move_to_both', 'set_gripper'):
        key, default = ('steps', 4) if method == 'set_gripper' else ('max_steps', 40)
        expr = values.get(key, ast.Constant(default))
        cap = expr.value if isinstance(expr, ast.Constant) and type(expr.value) is int and expr.value > 0 else None
    return {'method': method, 'kind': 'observe' if method == 'state' else 'actuate',
            'argument_binding_dependencies': arguments, 'jaw_command_signs': commands,
            'arm_selector': arm, 'declared_step_cap': cap}


def extract(parent, *, start_statement, roots):
    """Inspect from the boundary before start_statement; roots are live values.

    Root order must be supplied in source-definition order by the caller. Other
    preexisting variables are independent boundary values for this analysis.
    Rebinding a tracked name does not retroactively change its earlier copies.
    Object mutation is unsupported, so aliases cannot silently invalidate this.
    """
    code = [s for c in python_cells(parent['responses']) for s in ast.parse(c['code']).body]
    if type(start_statement) is not int or not 0 <= start_statement <= len(code):
        raise ValueError('invalid source boundary')
    if (not isinstance(roots, list) or len(set(roots)) != len(roots)
            or any(not isinstance(n, str) or not n.isidentifier() or n in MODULES for n in roots)):
        raise ValueError('unique non-reserved source binding names required')
    prior = set().union(*(names(s, ast.Store) for s in code[:start_statement]))
    if prior & (MODULES | PURE_BUILTINS | {'print'}):
        raise ValueError('source shadows a recognized API or builtin')
    if not set(roots) <= prior:
        raise ValueError('root has no earlier source definition')
    env = {name: frozenset() for name in prior}
    env.update({name: frozenset((i,)) for i, name in enumerate(roots)})
    events, locations, barrier = [], [], None
    for index, statement in enumerate(code[start_statement:], start_statement):
        try:
            pending_events = []
            if isinstance(statement, ast.Assign):
                if len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
                    raise Unsupported('mutation_or_destructuring')
                target, value = statement.targets[0].id, statement.value
            elif isinstance(statement, ast.Expr):
                target, value = None, statement.value
            else:
                raise Unsupported('compound_or_unsupported_statement')
            if target in MODULES | PURE_BUILTINS | {'print'}:
                raise Unsupported('reserved_name_rebinding')
            if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == 'print' and target is None):
                # Evaluate known robot calls inside logging in source order.
                value_dependencies = union(dependencies(a, env, pending_events) for a in value.args)
                if value.keywords:
                    raise Unsupported('unsupported_print_arguments')
            else:
                value_dependencies = dependencies(value, env, pending_events)
            if target is not None:
                env[target] = value_dependencies
            events.extend(pending_events); locations.extend([index]*len(pending_events))
        except Unsupported as exc:
            barrier = {'statement': index, 'reason': str(exc)}
            break
    features = {'binding_count': len(roots), 'events': events,
                'complete_suffix': barrier is None,
                'unknown_reason': barrier['reason'] if barrier else None}
    return {'schema': 'explicit-continuation-dependencies-v1', 'features': features,
            'audit': {'private_roots': roots, 'start_statement': start_statement,
                      'event_statements': locations, 'barrier': barrier,
                      'source_ast_sha256': digest(ast.dump(ast.Module(body=code, type_ignores=[]), include_attributes=False))},
            'scope': 'Explicit may-dependencies from current bound values only; no prediction of branch execution, physical effects, historical intent, or recovery necessity. Unsupported suffixes remain partial.'}
