"""Describe a conservative future API sequence without executing source code."""
import ast

from repro.program_learning.analysis import python_cells, names
from repro.recovery_suffix_context.dependencies import dependencies, Unsupported, MODULES, PURE_BUILTINS

OPCODES = {'state': 0, 'move_to': 1, 'move_to_both': 2, 'set_gripper': 3}
UNKNOWN = (False, ())


def robot_calls(node):
    return [n for n in ast.walk(node) if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
        and n.func.value.id == 'robo']


def terminal_guard(node):
    return (isinstance(node, ast.If) and not node.orelse
        and isinstance(node.test, ast.UnaryOp) and isinstance(node.test.op, ast.Not)
        and isinstance(node.test.operand, ast.Attribute) and node.test.operand.attr == 'done'
        and isinstance(node.test.operand.value, ast.Name) and node.test.operand.value.id == 'robo')


def compact(event, conditional):
    arm = event['arm_selector']
    selector = -1 if arm['kind'] == 'both' else arm.get('value') if arm['kind'] == 'literal' else None
    signs = event['jaw_command_signs']
    sign = lambda v: 1 if v in ('positive', 'open') else -1 if v in ('nonpositive', 'close') else None
    method = event['method']
    first = signs.get('gripper0') if method == 'move_to_both' else signs.get('close' if method == 'set_gripper' else 'gripper')
    return (OPCODES[method], selector, sign(first), sign(signs.get('gripper1')),
        event['declared_step_cap'], conditional)


def describe(statements, start):
    """Return known prefix plus completeness; caps are not predicted durations."""
    prior = set().union(*(names(s, ast.Store) for s in statements[:start]))
    reserved = MODULES | PURE_BUILTINS | {'print'}
    if prior & reserved: raise ValueError('source shadows recognized API/builtin')
    env = {name: frozenset() for name in prior}
    events = []

    def inspect(statement, conditional=False):
        if terminal_guard(statement):
            for child in statement.body: inspect(child, True)
            return
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
            target, expression = statement.targets[0], statement.value
            if isinstance(target, ast.Name):
                if target.id in reserved: raise Unsupported('reserved_name_rebinding')
            elif (isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
                    and target.value.id in env and isinstance(target.slice, ast.Constant)
                    and type(target.slice.value) is int):
                # Only operation types/literal arguments are exposed. Mutation
                # can change dynamic values, which remain explicitly unknown.
                pass
            else: raise Unsupported('unsupported_assignment')
        elif isinstance(statement, ast.Expr):
            target, expression = None, statement.value
        else: raise Unsupported('unknown_control_flow')
        pending = []
        if (target is None and isinstance(expression, ast.Call)
                and isinstance(expression.func, ast.Name) and expression.func.id == 'print'):
            if expression.keywords: raise Unsupported('unsupported_print_keywords')
            for item in expression.args: dependencies(item, env, pending)
        else:
            dependencies(expression, env, pending)
        if isinstance(target, ast.Name): env[target.id] = frozenset()
        events.extend(compact(e, conditional) for e in pending)

    for index in range(start, len(statements)):
        # A partially inspected compound statement must not claim an executable
        # prefix: discard its pending events and definitions on any barrier.
        before = len(events)
        try: inspect(statements[index])
        except Unsupported as error:
            del events[before:]
            return (False, tuple(events)), {'statement': index, 'reason': str(error)}
    return (True, tuple(events)), None


def contexts(parent):
    statements = [s for c in python_cells(parent['responses']) for s in ast.parse(c['code']).body]
    output = []
    for index, statement in enumerate(statements):
        calls = robot_calls(statement)
        moves = [c for c in calls if c.func.attr == 'move_to']
        if not moves: continue
        if not isinstance(statement, (ast.Expr, ast.Assign)) or len(moves) != 1 or len(calls) != 1:
            raise ValueError('one unconditional move and no other robot call per annotated statement required')
        descriptor, barrier = describe(statements, index+1)
        output.append({'statement': index, 'descriptor': descriptor, 'barrier': barrier})
    return output
