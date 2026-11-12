"""Specialize a known API method without weakening the native policy checker."""
import ast
import copy
import json

from repro.program_learning.artifacts import validate_program, seal
from repro.program_learning.analysis import python_cells
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA, validate_candidate
from repro.skill_groups.compiler import extract_cells
from repro.skill_groups.runtime import prelude as generic_prelude

from repro.skill_group_flow.constants import fold_constants
from .suites import preserve_suites

UNKNOWN = object()


def literal(node):
    try: return ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError): return UNKNOWN


class Specialize(ast.NodeTransformer):
    """Fold only method-dependent literal tests; never execute user code."""
    def __init__(self, method): self.method = method

    def visit_Name(self, node):
        return ast.copy_location(ast.Constant(self.method), node) if node.id == 'method' and isinstance(node.ctx, ast.Load) else node

    def visit_FunctionDef(self, node):
        # A helper can shadow the outer method parameter. Preserve that lexical
        # scope, even though it may remain too polymorphic for native analysis.
        args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        if any(arg.arg == 'method' for arg in args): return node
        return self.generic_visit(node)

    def visit_Compare(self, node):
        node = self.generic_visit(node)
        values = [literal(value) for value in [node.left, *node.comparators]]
        if any(value is UNKNOWN for value in values): return node
        result = True
        for op, left, right in zip(node.ops, values, values[1:]):
            if isinstance(op, ast.Eq): value = left == right
            elif isinstance(op, ast.NotEq): value = left != right
            elif isinstance(op, (ast.In, ast.NotIn)) and isinstance(right, (tuple, list, str)):
                try: value = left in right
                except TypeError: return node
                if isinstance(op, ast.NotIn): value = not value
            else: return node
            result = result and value
        return ast.copy_location(ast.Constant(result), node)

    def visit_UnaryOp(self, node):
        node = self.generic_visit(node)
        value = literal(node.operand)
        return ast.copy_location(ast.Constant(not value), node) if isinstance(node.op, ast.Not) and value is not UNKNOWN else node

    def visit_BoolOp(self, node):
        node = self.generic_visit(node)
        # Drop only a known leading operand. Unknown expressions retain both
        # their side effects and Python's operand-valued and/or semantics.
        values = list(node.values)
        while len(values) > 1:
            first = literal(values[0])
            if first is UNKNOWN: break
            short = not bool(first) if isinstance(node.op, ast.And) else bool(first)
            if short: return values[0]
            values.pop(0)
        return values[0] if len(values) == 1 else ast.copy_location(ast.BoolOp(op=node.op, values=values), node)

    def visit_If(self, node):
        node.test = self.visit(node.test)
        known = literal(node.test)
        if known is not UNKNOWN:
            selected = node.body if bool(known) else node.orelse
            result = []
            for statement in selected:
                value = self.visit(statement)
                result.extend(value if isinstance(value, list) else [value])
            return result
        node.body = self.block(node.body)
        node.orelse = self.block(node.orelse)
        return node

    def visit_IfExp(self, node):
        node.test = self.visit(node.test)
        known = literal(node.test)
        if known is not UNKNOWN: return self.visit(node.body if bool(known) else node.orelse)
        node.body, node.orelse = self.visit(node.body), self.visit(node.orelse)
        return node

    def block(self, nodes):
        result = []
        for node in nodes:
            value = self.visit(node)
            result.extend(value if isinstance(value, list) else [value])
        return result


def specialized_prelude(graph, versions, policy=None, horizon=50):
    tree = ast.parse(generic_prelude(graph, versions, policy, horizon))
    originals = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name.startswith(('hs_guard_', 'hs_version_'))}
    clones, mappings, skipped = [], {}, {}
    methods = sorted({site['method'] for site in graph['sites']})
    for method in methods:
        transform = Specialize(method)
        for index, version in enumerate(versions):
            if version['scope'] != graph['interface_scope']: continue
            # Defining a helper with the outer parameter's name would rebind it;
            # reject ambiguity instead of incorrectly substituting that name.
            if any(isinstance(n, ast.FunctionDef) and n.name == 'method' for n in ast.walk(ast.parse(version['body']))):
                raise ValueError('method parameter rebound by helper definition')
            guard_name, version_name = 'hs_guard_'+str(index), 'hs_version_'+str(index)
            guard = copy.deepcopy(originals[guard_name])
            guard.body = fold_constants(transform.block(guard.body))
            known = literal(guard.body[0].value)
            if known is not UNKNOWN and not bool(known):
                skipped[(method, guard_name)] = True
                continue
            for name in (guard_name, version_name):
                clone = guard if name == guard_name else copy.deepcopy(originals[name])
                if name == version_name: clone.body = fold_constants(transform.block(clone.body))
                clone.name = name+'_'+method
                mappings[(method, name)] = clone.name
                clones.append(clone)

    class Wrapper(ast.NodeTransformer):
        def __init__(self, method): self.method = method

        def visit_If(self, node):
            calls = [n for n in ast.walk(node.test) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
            if any(skipped.get((self.method, call.func.id)) for call in calls):
                if node.orelse: raise ValueError('unexpected generated guard else branch')
                return []
            return self.generic_visit(node)

        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name) and (self.method, node.func.id) in mappings:
                node.func.id = mappings[(self.method, node.func.id)]
            return node

    output = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in originals: continue
        if isinstance(node, ast.FunctionDef) and node.name.startswith('hs_call_'):
            node = Wrapper(node.name[len('hs_call_'):]).visit(node)
        output.append(node)
    # Definitions are installed before any original source statements execute.
    tree.body = [*clones, *output]
    return ast.unparse(ast.fix_missing_locations(preserve_suites(tree)))


def compile_groups(parent, structure, versions, ref, policy=None):
    bundle, _ = validate_program(parent)
    if parent['kind'] != 'original': raise ValueError('original program ancestry required')
    scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
    cells = [{'title': f'source-{i}', 'code': c['code']} for i, c in enumerate(python_cells(parent['responses']))]
    changed, graph = extract_cells(cells, structure, scope)
    changed[0]['code'] = specialized_prelude(graph, versions, policy, parent['max_episode_steps'])+'\n\n'+changed[0]['code']
    finish = next(json.loads(c['function']['arguments']) for r in parent['responses'] for c in r.get('tool_calls', []) if c['function']['name'] == 'finish')
    candidate = validate_candidate({'schema': SCHEMA, 'task': parent['task'], 'source_bundle_sha256': bundle['bundle_sha256'],
        'parent_policy_sha256': parent['source_policy_sha256'], 'cells': changed, 'finish': finish})
    return {'program': candidate_program(parent, candidate, ref), 'graph': seal(graph), 'versions': versions,
            'policy': policy or {'kind': 'none'},
            'scope': 'native inline groups with method specialization, local constant folding and required-suite preservation; no task/seed specialization or weakened native validation'}
