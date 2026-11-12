"""Propagate immutable local literals, retaining unknown physical control flow."""
import ast
import copy
import math

from repro.skill_group_specialization.compiler import Specialize, UNKNOWN, literal


def scalar(node):
    value = literal(node)
    if type(value) not in (type(None), bool, int, float, str): return UNKNOWN
    if isinstance(value, float) and not math.isfinite(value): return UNKNOWN
    return value


class Expression(Specialize):
    def __init__(self, env): self.env = env

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and node.id in self.env:
            return ast.copy_location(copy.deepcopy(self.env[node.id]), node)
        return node

    def visit_FunctionDef(self, node): return node
    # Comprehensions introduce their own bindings. Keeping their expressions
    # unchanged avoids substituting an outer literal into a shadowed target.
    def visit_ListComp(self, node): return node
    def visit_SetComp(self, node): return node
    def visit_DictComp(self, node): return node
    def visit_GeneratorExp(self, node): return node


def written(nodes):
    return {n.id for node in nodes for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))}


def merge(left, right):
    return {name: value for name, value in left.items() if name in right and
            ast.dump(value, include_attributes=False) == ast.dump(right[name], include_attributes=False)}


def block(nodes, env):
    output = []
    env = dict(env)
    for original in nodes:
        node = copy.deepcopy(original)
        rewrite = Expression(env)
        if isinstance(node, ast.Assign):
            node.value = rewrite.visit(node.value)
            value = scalar(node.value)
            # Tuple unpacking or mutable objects lose support conservatively.
            for name in written(node.targets): env.pop(name, None)
            if value is not UNKNOWN:
                for target in node.targets:
                    if isinstance(target, ast.Name): env[target.id] = ast.Constant(value)
        elif isinstance(node, ast.AnnAssign):
            if node.value is not None: node.value = rewrite.visit(node.value)
            for name in written([node.target]): env.pop(name, None)
            if node.value is not None and isinstance(node.target, ast.Name):
                value = scalar(node.value)
                if value is not UNKNOWN: env[node.target.id] = ast.Constant(value)
        elif isinstance(node, ast.AugAssign):
            node.value = rewrite.visit(node.value)
            for name in written([node.target]): env.pop(name, None)
        elif isinstance(node, ast.If):
            node.test = rewrite.visit(node.test)
            value = literal(node.test)
            if value is not UNKNOWN:
                selected, env = block(node.body if bool(value) else node.orelse, env)
                output.extend(selected)
                continue
            node.body, left = block(node.body, env)
            node.orelse, right = block(node.orelse, env)
            env = merge(left, right)
        elif isinstance(node, (ast.For, ast.While)):
            changed = written([node])
            safe = {name: value for name, value in env.items() if name not in changed}
            if isinstance(node, ast.For): node.iter = Expression(safe).visit(node.iter)
            else: node.test = Expression(safe).visit(node.test)
            node.body, _ = block(node.body, safe)
            node.orelse, _ = block(node.orelse, safe)
            env = safe
        elif isinstance(node, ast.FunctionDef):
            # Helpers can read outer names later, after those names change.
            # Preserve their bodies/defaults and invalidate only the new binding.
            env.pop(node.name, None)
        elif isinstance(node, ast.Delete):
            for name in written(node.targets): env.pop(name, None)
        elif isinstance(node, (ast.Expr, ast.Return)):
            if node.value is not None: node.value = rewrite.visit(node.value)
        else:
            # Unsupported statements retain their original expression semantics.
            for name in written([node]): env.pop(name, None)
        output.append(node)
    return output, env


def fold_constants(nodes):
    return block(nodes, {})[0]
