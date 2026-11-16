"""Scope-correct list comprehensions for the read-only continuation monitor.

This is a new validator version. Frozen v1 modules and model outputs stay intact.
Only a validation-only AST aliases bound names; executable code is never changed.
"""
import ast
from unittest.mock import patch

from repro.recovery_runtime_suffix import compiler as original

_original_validate = original.validate

INPUTS = frozenset(('state previous result target gripper arm yaw pitch tol speed '
    'cap budget continuation np math abs min max float int bool len list tuple').split())
CALLS = frozenset('np math abs min max float int bool len list tuple'.split())


class ScopedMonitor(ast.NodeTransformer):
    def __init__(self):
        self.bound = set()

    def visit_Name(self, node):
        if not isinstance(node.ctx, ast.Load):
            raise ValueError('monitor assignment outside comprehension binding')
        if node.id in self.bound:
            return ast.copy_location(ast.Name(id='previous', ctx=ast.Load()), node)
        if node.id not in INPUTS:
            raise ValueError('monitor has undeclared input')
        return node

    def binding(self, node):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            if node.id in INPUTS or node.id.startswith(('_', 'pl_', 'ev_')):
                raise ValueError('comprehension binding shadows reserved context')
            self.bound.add(node.id)
            return ast.copy_location(ast.Name(id='previous', ctx=ast.Store()), node)
        if isinstance(node, (ast.Tuple, ast.List)):
            node.elts = [self.binding(n) for n in node.elts]
            return node
        raise ValueError('unsupported comprehension binding')

    def visit_ListComp(self, node):
        outer = self.bound.copy()
        try:
            for generator in node.generators:
                if generator.is_async:
                    raise ValueError('asynchronous monitor comprehension')
                # Python evaluates each iterable before binding its target.
                generator.iter = self.visit(generator.iter)
                generator.target = self.binding(generator.target)
                generator.ifs = [self.visit(n) for n in generator.ifs]
            node.elt = self.visit(node.elt)
            return node
        finally:
            self.bound = outer

    def visit_Call(self, node):
        root = node.func
        while isinstance(root, ast.Attribute):
            root = root.value
        if not isinstance(root, ast.Name) or root.id not in CALLS or root.id in self.bound:
            raise ValueError('monitor call has unsupported root')
        return self.generic_visit(node)

    def generic_visit(self, node):
        if isinstance(node, (ast.GeneratorExp, ast.SetComp, ast.DictComp, ast.NamedExpr,
                             ast.Lambda, ast.Await, ast.Yield, ast.YieldFrom)):
            raise ValueError('unsupported monitor expression construct')
        return super().generic_visit(node)


def validate(body, monitor):
    normalized = ScopedMonitor().visit(ast.parse(monitor, mode='eval'))
    _original_validate(body, ast.unparse(normalized))


def application(parent, ref, *, body, monitor, masked=False):
    # Capture the original callable before patching its module attribute.
    # validate() itself must keep using the original implementation.
    with patch.object(original, 'validate', validate):
        return original.application(parent, ref, body=body, monitor=monitor, masked=masked)
