"""Polymorphic action transducers with native return values and local memory."""
import ast
import math
import re

from repro.program_learning.analysis import SESSION_NAMES

PARAMETERS = ('method', 'args', 'memory', 'features', 'group', 'original')


def validate_guard(source):
    if not isinstance(source, str) or not 0 < len(source) <= 1800: raise ValueError('applicability expression size')
    tree = ast.parse(source, mode='eval')
    allowed = (ast.Expression, ast.Name, ast.Load, ast.Constant, ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Dict,
        ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Add, ast.Sub, ast.Mult, ast.Div,
        ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
        ast.In, ast.NotIn, ast.Is, ast.IsNot, ast.Call, ast.Attribute)
    if sum(1 for _ in ast.walk(tree)) > 180: raise ValueError('applicability expression complexity')
    for n in ast.walk(tree):
        if not isinstance(n, allowed): raise ValueError('unsupported applicability construct')
        if isinstance(n, ast.Name) and n.id not in set(PARAMETERS)-{'original'} | {'len', 'min', 'max', 'abs', 'float', 'int', 'bool'}:
            raise ValueError('unobservable applicability name')
        if isinstance(n, ast.Attribute) and n.attr != 'get': raise ValueError('applicability attribute')
        if isinstance(n, ast.Call):
            pure = isinstance(n.func, ast.Name) and n.func.id in ('len', 'min', 'max', 'abs', 'float', 'int', 'bool')
            getter = isinstance(n.func, ast.Attribute) and n.func.attr == 'get' and isinstance(n.func.value, ast.Name) and n.func.value.id in ('args', 'memory', 'group')
            if not (pure or getter) or n.keywords: raise ValueError('applicability must be side-effect free')
        if isinstance(n, ast.Constant) and type(n.value) in (int, float) and (not math.isfinite(n.value) or abs(n.value) > 10000):
            raise ValueError('applicability constant')
    return source


def validate_version(value, known_parents=None):
    if type(value) is not dict or set(value) != {'id', 'parents', 'scope', 'rationale', 'failure_boundary', 'applicability', 'body'}:
        raise ValueError('group version fields')
    if not isinstance(value['id'], str) or re.fullmatch('[a-z][a-z0-9_]{0,39}', value['id']) is None: raise ValueError('group version id')
    if value['scope'] not in ('psm', 'ecm'): raise ValueError('group version scope')
    if type(value['parents']) is not list or any(not isinstance(p, str) for p in value['parents']) or len(set(value['parents'])) != len(value['parents']):
        raise ValueError('group version ancestry')
    if known_parents is not None and not set(value['parents']) <= set(known_parents): raise ValueError('unknown version parent')
    if any(not isinstance(value[k], str) or not value[k].strip() for k in ('rationale', 'failure_boundary')): raise ValueError('version explanation')
    validate_guard(value['applicability'])
    if not isinstance(value['body'], str) or not 0 < len(value['body']) <= 14000: raise ValueError('version body size')
    tree = ast.parse(value['body'])
    if not tree.body or not isinstance(tree.body[-1], ast.Return) or tree.body[-1].value is None:
        raise ValueError('native return value required')
    forbidden = (ast.ClassDef, ast.AsyncFunctionDef, ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal,
                 ast.Yield, ast.YieldFrom, ast.Await, ast.Try, ast.With, ast.Lambda, ast.NamedExpr)
    if any(isinstance(n, forbidden) for n in ast.walk(tree)): raise ValueError('unsupported version construct')
    local = set(PARAMETERS)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store): local.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.arg)): local.add(n.name if isinstance(n, ast.FunctionDef) else n.arg)
    allowed = set(SESSION_NAMES) | {'str', 'sorted', 'all', 'any'} | local
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            if n.id.startswith('hs_') or isinstance(n.ctx, ast.Load) and n.id not in allowed: raise ValueError('unbound or private runtime name')
            if not isinstance(n.ctx, ast.Load) and n.id in set(PARAMETERS) | set(SESSION_NAMES): raise ValueError('version rebinds an input/session name')
        if isinstance(n, ast.Attribute) and (n.attr.startswith('_') or n.attr == 'task'): raise ValueError('private or task identity access')
    return value
