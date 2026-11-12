"""Conservative guard feasibility from public, immutable group structure.

Unknown arguments, memory and observations remain unknown. This is an acquisition
filter, never a claim that a body will actually run or improve an episode.
No generated expression is evaluated with eval/exec.
"""
import ast
import operator

from repro.skill_groups.versions import validate_guard
from repro.skill_group_learning_v3.evidence import select_points

UNKNOWN = object()
COMPARISONS = {ast.Eq: operator.eq, ast.NotEq: operator.ne,
              ast.Lt: operator.lt, ast.LtE: operator.le,
              ast.Gt: operator.gt, ast.GtE: operator.ge,
              ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}


def truth(node, bindings):
    if isinstance(node, ast.BoolOp):
        values = [truth(child, bindings) for child in node.values]
        if isinstance(node.op, ast.And):
            return False if False in values else (True if all(v is True for v in values) else None)
        return True if True in values else (False if all(v is False for v in values) else None)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        result = truth(node.operand, bindings)
        return None if result is None else not result
    result = value(node, bindings)
    return None if result is UNKNOWN else bool(result)


def value(node, bindings):
    """A deliberately small abstract interpreter; unsupported means unknown."""
    if isinstance(node, ast.Constant): return node.value
    if isinstance(node, ast.Name): return bindings.get(node.id, UNKNOWN)
    if isinstance(node, (ast.List, ast.Tuple)):
        items = [value(child, bindings) for child in node.elts]
        if any(item is UNKNOWN for item in items): return UNKNOWN
        return tuple(items) if isinstance(node, ast.Tuple) else items
    if isinstance(node, ast.BoolOp):
        # Preserve Python operand values; truth-only folding here would be
        # unsound for expressions such as (unknown or 'move_to') == 'move_to'.
        result = UNKNOWN
        for child in node.values:
            result = value(child, bindings)
            if result is UNKNOWN: return UNKNOWN
            if isinstance(node.op, ast.And) and not result: return result
            if isinstance(node.op, ast.Or) and result: return result
        return result
    if isinstance(node, ast.IfExp):
        condition = truth(node.test, bindings)
        if condition is not None: return value(node.body if condition else node.orelse, bindings)
        return UNKNOWN
    if isinstance(node, ast.UnaryOp):
        item = value(node.operand, bindings)
        if item is UNKNOWN: return UNKNOWN
        if isinstance(node.op, ast.Not): return not item
        if type(item) in (int, float):
            if isinstance(node.op, ast.USub): return -item
            if isinstance(node.op, ast.UAdd): return +item
        return UNKNOWN
    if isinstance(node, ast.Subscript):
        source, key = value(node.value, bindings), value(node.slice, bindings)
        if source is UNKNOWN or key is UNKNOWN: return UNKNOWN
        try: return source[key]
        except (TypeError, KeyError, IndexError): return UNKNOWN
    if isinstance(node, ast.Call) and not node.keywords:
        args = [value(arg, bindings) for arg in node.args]
        if any(arg is UNKNOWN for arg in args): return UNKNOWN
        if isinstance(node.func, ast.Attribute) and node.func.attr == 'get':
            source = value(node.func.value, bindings)
            if type(source) is dict and len(args) in (1, 2):
                try: return source.get(*args)
                except TypeError: return UNKNOWN
        if isinstance(node.func, ast.Name) and node.func.id == 'len' and len(args) == 1:
            try: return len(args[0])
            except TypeError: return UNKNOWN
        return UNKNOWN
    if isinstance(node, ast.Compare):
        left = value(node.left, bindings)
        uncertain = False
        for op, child in zip(node.ops, node.comparators):
            right = value(child, bindings)
            compare = COMPARISONS.get(type(op))
            if left is UNKNOWN or right is UNKNOWN or compare is None:
                uncertain = True
            else:
                try:
                    if not compare(left, right): return False
                except (TypeError, ValueError): uncertain = True
            left = right
        return UNKNOWN if uncertain else True
    return UNKNOWN


def feasibility(point, version):
    if point['group']['scope'] != version['scope']:
        return {'possible': False, 'methods': {}, 'reason': 'scope_mismatch'}
    validate_guard(version['applicability'])
    tree = ast.parse(version['applicability'], mode='eval').body
    methods = {method: truth(tree, {'method': method, 'group': point['group']})
               for method in sorted(set(point['group']['methods']))}
    possible = any(result is not False for result in methods.values())
    return {'possible': possible, 'methods': methods,
            'reason': 'potential_body_site' if possible else 'guard_provably_false_for_all_methods'}


def probe_plan(cases, candidate, observations, cap):
    selected, decisions, jobs = {}, {}, []
    for case in cases:
        cid = case['id']
        selected[cid], decisions[cid] = {}, {}
        events = observations[cid]
        entries = events['entry'] if events is not None else []
        for version in candidate['versions']:
            vid = version['id']
            diagnostics = [{'index': point['index'], **feasibility(point, version)} for point in entries]
            allowed = {d['index'] for d in diagnostics if d['possible']}
            points = select_points({'entry': [p for p in entries if p['index'] in allowed]}, cap)
            selected[cid][vid], decisions[cid][vid] = points, diagnostics
            jobs.extend({'case': case, 'point': point, 'version': vid} for point in points)
    return {'schema': 'guard-feasible-probe-plan-v1', 'selected': selected,
            'decisions': decisions, 'jobs': jobs,
            'scope': 'structural guard feasibility only; args/memory/features unknown; actual applications are measured in full paid native trials'}
