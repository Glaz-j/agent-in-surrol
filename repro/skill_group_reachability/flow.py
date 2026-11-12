"""Conservative exit pruning with Python lexical bindings retained."""
import ast

from repro.repair.candidate import _Bindings
from repro.skill_group_suites.compiler import Specialize as PriorSpecialize
from repro.skill_group_flow.constants import fold_constants


def supported(source):
    statements = (ast.Expr, ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Delete,
                  ast.If, ast.For, ast.While, ast.FunctionDef, ast.Return,
                  ast.Raise, ast.Break, ast.Continue, ast.Assert, ast.Pass)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.stmt) and not isinstance(node, statements):
            raise ValueError('unsupported reachability statement: ' + type(node).__name__)
        if isinstance(node, (ast.Yield, ast.YieldFrom, ast.GeneratorExp, ast.Await, ast.NamedExpr, ast.Lambda)):
            raise ValueError('unsupported reachability expression: ' + type(node).__name__)


def retain_bindings(function, original):
    missing = sorted(set(original) - _Bindings(function.body, function.args).names)
    if missing:
        # A never-executed declaration retains local/cell classification without
        # retaining dead expressions, definitions or robot calls for the checker.
        declarations = [ast.Assign(targets=[ast.Name(id=name, ctx=ast.Store())], value=ast.Constant(None))
                        for name in missing]
        function.body.append(ast.If(test=ast.Constant(False), body=declarations, orelse=[]))
    return function


def exits(node):
    if isinstance(node, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
        return True
    if isinstance(node, ast.If):
        return bool(node.body and node.orelse and exits(node.body[-1]) and exits(node.orelse[-1]))
    # Loops may execute zero times; helper definitions do not exit their caller.
    return False


class Prune(ast.NodeTransformer):
    def block(self, nodes):
        result = []
        for node in nodes:
            node = self.visit(node)
            result.append(node)
            if exits(node):
                break
        return result

    def visit_FunctionDef(self, node):
        names = _Bindings(node.body, node.args).names
        node.body = self.block(node.body)
        return retain_bindings(node, names)

    def visit_If(self, node):
        node.body, node.orelse = self.block(node.body), self.block(node.orelse)
        return node

    def visit_For(self, node):
        node.body, node.orelse = self.block(node.body), self.block(node.orelse)
        return node

    visit_While = visit_For


class Specialize(PriorSpecialize):
    def visit_FunctionDef(self, node):
        names = _Bindings(node.body, node.args).names
        return retain_bindings(super().visit_FunctionDef(node), names)


def specialize_function(function, method):
    names = _Bindings(function.body, function.args).names
    function.body = fold_constants(Specialize(method).block(function.body))
    return retain_bindings(Prune().visit(function), names)
