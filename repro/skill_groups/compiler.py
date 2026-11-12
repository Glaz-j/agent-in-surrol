"""Learnable groups preserve source scopes and own explicit local memory.

Source statements remain inline. Every dynamic group entry creates a distinct
context passed explicitly to its native action wrappers. No global context
stack, function lifting, try/finally, or Python-state rollback is needed.
"""
import ast
import copy
import json

from repro.program_learning.analysis import python_cells
from repro.program_learning.artifacts import digest, seal, sha, validate_program
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA, validate_candidate
from repro.skill_roles.compiler import signatures, extract_cells as validate_roles, ADAPTERS, ROOT
from repro.skill_learning.compiler import validate_structure as validate_cuts, should_cut, safe_statement, flags


def validate_structure(rule):
    if type(rule) is not dict or set(rule) != {'cut_expression', 'max_statements', 'interface_mode'}:
        raise ValueError('group structure fields')
    if rule['interface_mode'] not in ('sequence', 'role_set'): raise ValueError('group interface mode')
    validate_cuts({'cut_expression': rule['cut_expression'], 'max_statements': rule['max_statements'], 'parameterize_literals': False})
    return rule


def bound_call(node, sigs):
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == 'robo' and node.func.attr in sigs): return None
    sig = sigs[node.func.attr]
    if any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords): return None
    if len(node.args) > len(sig['positional']): return None
    supplied = list(zip(sig['positional'], node.args))+[(k.arg, k.value) for k in node.keywords]
    names = [k for k, _ in supplied]
    if len(set(names)) != len(names) or set(names)-set(sig['roles']) or set(sig['roles'])-set(names)-set(sig['defaults']): return None
    return supplied


def extract_cells(cells, rule, scope):
    validate_structure(rule)
    # Reuse the reviewed stable-robot-binding checks, without lifting its calls.
    validate_roles(cells, scope)
    sigs = signatures(scope)
    trees = [ast.parse(c['code']) for c in cells]
    for tree in trees:
        for n in ast.walk(tree):
            name = n.id if isinstance(n, ast.Name) else n.arg if isinstance(n, ast.arg) else n.name if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else (n.asname or n.name).split('.')[0] if isinstance(n, ast.alias) else ''
            if name.startswith('hs_'): raise ValueError('group runtime namespace collision')
    groups, calls, barriers, interfaces = [], [], [], {}

    def region(nodes, path):
        result, pending, positions = [], [], []

        def flush():
            if not pending: return
            native_calls = [n for node in pending for n in ast.walk(node) if bound_call(n, sigs) is not None]
            if not native_calls:
                result.extend(copy.deepcopy(pending))
                pending.clear(); positions.clear()
                return
            # ast.walk is structural order, not necessarily expression evaluation
            # order. The descriptor makes no claim to predict dynamic call order.
            methods = [n.func.attr for n in native_calls]
            roles = {method: sigs[method]['roles'] for method in sorted(set(methods))}
            shape = methods if rule['interface_mode'] == 'sequence' else sorted(set(methods))
            descriptor = {'scope': scope, 'interface_mode': rule['interface_mode'], 'methods': shape,
                'roles': roles, 'action_count': len(native_calls), 'statement_count': len(pending),
                'has_grip': 'set_gripper' in methods, 'has_both': 'move_to_both' in methods}
            key = digest(descriptor)
            descriptor['key'] = key
            interfaces[key] = descriptor
            context = 'hs_context_'+str(len(groups))
            initial = {'group': descriptor, 'memory': {}, 'version': None, 'features': None, 'index': None}
            result.append(ast.Assign(targets=[ast.Name(id=context, ctx=ast.Store())], value=ast.parse(repr(initial), mode='eval').body))

            class Wrap(ast.NodeTransformer):
                def visit_Call(self, node):
                    provided = bound_call(node, sigs)
                    if provided is None: return self.generic_visit(node)
                    sig, method = sigs[node.func.attr], node.func.attr
                    role_names = {r: 'arg'+str(i) for i, r in enumerate(sig['roles'])}
                    # The original positional-then-keyword evaluation order is
                    # retained, even when canonical role order is different.
                    keywords = [ast.keyword(arg=role_names[r], value=self.visit(copy.deepcopy(value))) for r, value in provided]
                    present = {r for r, _ in provided}
                    keywords += [ast.keyword(arg=role_names[r], value=ast.parse(sig['defaults'][r], mode='eval').body)
                                 for r in sig['roles'] if r not in present]
                    calls.append({'path': path+[node.lineno, node.col_offset], 'group': len(groups), 'method': method,
                        'source_ast_sha256': digest(ast.dump(node, include_attributes=False)),
                        'bindings': {k.arg: ast.unparse(k.value) for k in keywords}})
                    return ast.copy_location(ast.Call(func=ast.Name(id='hs_call_'+method, ctx=ast.Load()),
                        args=[ast.Name(id=context, ctx=ast.Load())], keywords=keywords), node)

            result.extend(Wrap().visit(copy.deepcopy(node)) for node in pending)
            groups.append({'index': len(groups), 'context': context, 'key': key, 'descriptor': descriptor,
                'source_statement_paths': [path+[i] for i in positions], 'source_ast_sha256': digest([ast.dump(n, include_attributes=False) for n in pending])})
            pending.clear(); positions.clear()

        for i, node in enumerate(nodes):
            if safe_statement(node) or isinstance(node, ast.Return) and node.value is not None and safe_statement(ast.Expr(value=node.value)):
                if pending and (len(pending) >= rule['max_statements'] or should_cut(rule, pending[-1], node, len(pending))): flush()
                pending.append(node); positions.append(i)
                if isinstance(node, ast.Return): flush()
                continue
            flush()
            changed = copy.deepcopy(node)
            if isinstance(changed, (ast.If, ast.For, ast.While, ast.FunctionDef)):
                changed.body = region(changed.body, path+[i, 'body'])
                if hasattr(changed, 'orelse'): changed.orelse = region(changed.orelse, path+[i, 'orelse'])
            else:
                barriers.append({'path': path+[i], 'reason': type(node).__name__, 'unwrapped_actions': flags([node])['actuation_count']})
            result.append(changed)
        flush()
        return result

    changed = []
    for i, (cell, tree) in enumerate(zip(cells, trees)):
        tree.body = region(tree.body, [i])
        changed.append({'title': cell['title'], 'code': ast.unparse(ast.fix_missing_locations(tree))})
    path, _ = ADAPTERS[scope]
    total_actions = sum(flags(tree.body)['actuation_count'] for tree in [ast.parse(c['code']) for c in cells])
    graph = {'structure': rule, 'interface_scope': scope, 'groups': groups, 'sites': calls,
        'interfaces': interfaces, 'signatures': sigs, 'barriers': barriers,
        'static_groups': len(groups), 'static_calls': len(calls), 'unique_interfaces': len(interfaces),
        'direct_native_actions': total_actions, 'unwrapped_native_actions': total_actions-len(calls),
        'adapter': {'path': path, 'sha256': sha(ROOT/path)},
        'scope': 'inline straight-line groups with explicit per-entry memory; structural sequence is not dynamic execution order; opaque statements remain native'}
    return changed, graph


def compile_groups(parent, structure, versions, ref, policy=None):
    from .runtime import prelude
    bundle, _ = validate_program(parent)
    if parent['kind'] != 'original': raise ValueError('original program ancestry required')
    scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
    cells = [{'title': f'source-{i}', 'code': c['code']} for i, c in enumerate(python_cells(parent['responses']))]
    changed, graph = extract_cells(cells, structure, scope)
    changed[0]['code'] = prelude(graph, versions, policy, parent['max_episode_steps'])+'\n\n'+changed[0]['code']
    finish = next(json.loads(c['function']['arguments']) for r in parent['responses'] for c in r.get('tool_calls', []) if c['function']['name'] == 'finish')
    candidate = validate_candidate({'schema': SCHEMA, 'task': parent['task'], 'source_bundle_sha256': bundle['bundle_sha256'],
        'parent_policy_sha256': parent['source_policy_sha256'], 'cells': changed, 'finish': finish})
    return {'program': candidate_program(parent, candidate, ref), 'graph': seal(graph),
        'versions': versions, 'policy': policy or {'kind': 'none'},
        'scope': 'native source statements remain inline; grouping controls memory lifetime and one version choice per dynamic group entry'}
