"""Public checkpoint features and conservative static continuation descriptors.

Descriptors inspect code without executing it. They describe a restricted
straight-line public API program, not arbitrary Python semantics or future
robot success. Unknown calls and control flow stop the static scan.
"""
import ast
import math

from repro.boundary_learning.compiler import strip_checkpoint
from repro.recovery_joint.applicability import (
    FEATURES as STATE_NAMES, EXPRESSIONS as STATE_EXPRESSIONS,
    MARGINS as STATE_MARGINS, observable_features)

MODES = ('state', 'geometry', 'continuation')
OPERATIONS = ('move', 'both', 'close', 'release', 'grip_unknown', 'unknown', 'end')
GEOMETRY_NAMES = tuple(f'{relation}_{axis}' for relation in
                       ('target_minus_grasp', 'target_minus_place', 'tip_minus_target') for axis in 'xyz')
CONTEXT_NAMES = tuple('next_'+name for name in OPERATIONS) + (
    'next_same_arm', 'next_other_arm', 'next_arm_unknown',
    'next_jaw_closed', 'next_jaw_open', 'next_jaw_unknown', 'observe_before_next')
PURE_CALLS = {'print', 'abs', 'min', 'max', 'float', 'int', 'bool', 'len',
              'list', 'tuple', 'dict', 'sum', 'round', 'range', 'enumerate', 'zip'}


def _literal(node):
    try:
        value = ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError):
        return None
    return value if type(value) in (bool, int, float) and math.isfinite(value) else None


def _argument(call, name, position, default=None):
    return next((k.value for k in call.keywords if k.arg == name),
                call.args[position] if len(call.args) > position else ast.Constant(default))


def _operation(call):
    name = call.func.id
    arm = _literal(_argument(call, 'arm', 99, 0))
    arm = arm if type(arm) is int and arm in (0, 1) else None
    if name == 'pl_grip':
        close = _literal(_argument(call, 'close', 0, True))
        op = 'close' if close is True else 'release' if close is False else 'grip_unknown'
        jaw = -1 if close is True else 1 if close is False else None
    elif name == 'pl_move':
        op = 'move'
        value = _literal(_argument(call, 'gripper', 1))
        jaw = (-1 if value < 0 else 1) if type(value) in (int, float) and value != 0 else None
    else:
        op, arm, jaw = 'both', None, None
    return {'operation': op, 'arm': arm, 'jaw': jaw}


def _expressions(node):
    """Yield effects in evaluation order; 'unknown' is an opaque barrier."""
    if isinstance(node, (ast.Name, ast.Constant)):
        return
    if isinstance(node, ast.Call):
        # An arbitrary callable expression can have effects before its arguments.
        if not isinstance(node.func, (ast.Name, ast.Attribute)):
            yield 'unknown'
            return
        if isinstance(node.func, ast.Attribute):
            yield from _expressions(node.func.value)
        for arg in node.args:
            yield from _expressions(arg)
        for keyword in node.keywords:
            yield from _expressions(keyword.value)
        if any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords):
            yield 'unknown'
            return
        if isinstance(node.func, ast.Name):
            if node.func.id in ('pl_move', 'pl_grip', 'pl_both'):
                yield _operation(node)
            elif node.func.id == 'pl_observe':
                yield 'observe'
            elif node.func.id not in PURE_CALLS:
                yield 'unknown'
        elif not (isinstance(node.func.value, ast.Name) and node.func.value.id in ('np', 'math')):
            # Includes user helpers and methods on mutable/unknown aliases.
            yield 'unknown'
    elif isinstance(node, ast.Attribute):
        yield from _expressions(node.value)
    elif isinstance(node, ast.Subscript):
        yield from _expressions(node.value)
        yield from _expressions(node.slice)
    elif isinstance(node, ast.BinOp):
        yield from _expressions(node.left)
        yield from _expressions(node.right)
    elif isinstance(node, ast.UnaryOp):
        yield from _expressions(node.operand)
    elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        for value in node.elts:
            yield from _expressions(value)
    elif isinstance(node, ast.Dict):
        for key, value in zip(node.keys, node.values):
            if key is None:
                yield 'unknown'
            else:
                yield from _expressions(key)
            yield from _expressions(value)
    elif isinstance(node, ast.Compare) and len(node.ops) == 1:
        yield from _expressions(node.left)
        yield from _expressions(node.comparators[0])
    else:
        # Short-circuit expressions, comprehensions, generators, slices and
        # dynamic callable expressions are deliberately not guessed.
        yield 'unknown'


def _statement(node):
    if isinstance(node, ast.Expr):
        yield from _expressions(node.value)
    elif isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) for t in node.targets):
        yield from _expressions(node.value)
    elif isinstance(node, ast.Pass):
        return
    else:
        yield 'unknown'


def describe(statements):
    observed = False
    for statement in statements:
        for event in _statement(statement):
            if event == 'observe':
                observed = True
            elif event == 'unknown':
                return {'operation': 'unknown', 'arm': None, 'jaw': None, 'observes_before': observed}
            else:
                return {**event, 'observes_before': observed}
    return {'operation': 'end', 'arm': None, 'jaw': None, 'observes_before': observed}


def continuations(cells):
    """Map native boundary indices to descriptors, without using titles/IDs."""
    if len(cells) < 2:
        raise ValueError('runtime and source cells required')
    groups = []
    for index, cell in enumerate(cells[1:]):
        nodes = strip_checkpoint(cell)
        call = ast.parse(cell['code']).body[-1].value
        if (len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant)
                or type(call.args[0].value) is not int or call.args[0].value != index):
            raise ValueError('source checkpoint mapping differs')
        groups.append(nodes)
    return [describe([n for group in groups[index+1:] for n in group]) for index in range(len(groups))]


def validate_context(context):
    if (set(context) != {'operation', 'arm', 'jaw', 'observes_before'}
            or context['operation'] not in OPERATIONS
            or context['arm'] is not None and (type(context['arm']) is not int or context['arm'] not in (0, 1))
            or context['jaw'] is not None and (type(context['jaw']) is not int or context['jaw'] not in (-1, 1))
            or type(context['observes_before']) is not bool):
        raise ValueError('invalid public continuation descriptor')
    return context


def schema(mode):
    if mode not in MODES:
        raise ValueError('unknown representation mode')
    names = list(STATE_NAMES)
    margins = list(STATE_MARGINS)
    if mode != 'state':
        names += list(GEOMETRY_NAMES)
        margins += [.5]*len(GEOMETRY_NAMES)
    if mode == 'continuation':
        names += list(CONTEXT_NAMES)
        margins += [0.]*len(CONTEXT_NAMES)
    return names, margins


def expressions(mode, context=None):
    schema(mode)
    result = list(STATE_EXPRESSIONS)
    if mode != 'state':
        for lhs, rhs in (('target', 'previous.grasp_point'), ('target', 'previous.place_point'),
                         ('result.final_xyz', 'target')):
            for axis in range(3):
                result.append(f'max(-10.0, min(10.0, ({lhs}[{axis}] - {rhs}[{axis}]) / max(0.000001, 0.01 * state.world_scale)))')
    if mode == 'continuation':
        context = validate_context(context)
        result += [repr(float(context['operation'] == op)) for op in OPERATIONS]
        arm, jaw = context['arm'], context['jaw']
        result += [f'float(arm == {arm})' if arm is not None else '0.0',
                   f'float(arm != {arm})' if arm is not None else '0.0', repr(float(arm is None)),
                   repr(float(jaw == -1)), repr(float(jaw == 1)), repr(float(jaw is None)),
                   repr(float(context['observes_before']))]
    return result


def features(point, mode, context=None):
    schema(mode)
    values = observable_features(point['features'])
    if mode != 'state':
        state, move = point['cached_state'], point['last_move']
        scale = .01*state['world_scale']
        if type(scale) not in (int, float) or not math.isfinite(scale) or scale <= 0:
            raise ValueError('positive public world scale required')
        for left, right in ((move['target_xyz'], state['grasp_point']),
                            (move['target_xyz'], state['place_point']),
                            (move['final_xyz'], move['target_xyz'])):
            if len(left) != 3 or len(right) != 3:
                raise ValueError('three-dimensional public geometry required')
            for a, b in zip(left, right):
                if any(type(v) not in (int, float) or not math.isfinite(v) for v in (a, b)):
                    raise ValueError('finite public geometry required')
                values.append(max(-10., min(10., (a-b)/max(.000001, scale))))
    if mode == 'continuation':
        context = validate_context(context)
        arm, jaw = context['arm'], context['jaw']
        if type(point['arm']) is not int or point['arm'] not in (0, 1):
            raise ValueError('public active arm required')
        values += [float(context['operation'] == op) for op in OPERATIONS]
        values += [float(arm is not None and point['arm'] == arm),
                   float(arm is not None and point['arm'] != arm), float(arm is None),
                   float(jaw == -1), float(jaw == 1), float(jaw is None), float(context['observes_before'])]
    return values
