"""Specialize native transducers while preserving exits and guard evaluation."""
import ast
import copy
import json

from repro.program_learning.artifacts import validate_program, seal
from repro.program_learning.analysis import python_cells
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA, validate_candidate
from repro.skill_groups.compiler import extract_cells
from repro.skill_groups.runtime import prelude as generic_prelude
from repro.skill_group_suites.compiler import UNKNOWN, literal
from repro.skill_group_suites.suites import preserve_suites
from repro.skill_probe_coverage.selection import truth
from .flow import specialize_function, supported


def specialized_prelude(graph, versions, policy=None, horizon=50):
    for version in versions:
        supported(version['body'])
    tree = ast.parse(generic_prelude(graph, versions, policy, horizon))
    originals = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name.startswith(('hs_guard_', 'hs_version_'))}
    clones, mappings, skipped, guard_only = [], {}, set(), set()
    methods = sorted({site['method'] for site in graph['sites']})
    for method in methods:
        for index, version in enumerate(versions):
            if version['scope'] != graph['interface_scope']:
                continue
            if any(isinstance(n, ast.FunctionDef) and n.name == 'method'
                   for n in ast.walk(ast.parse(version['body']))):
                raise ValueError('method parameter rebound by helper definition')
            guard_name, version_name = 'hs_guard_' + str(index), 'hs_version_' + str(index)
            guard = specialize_function(copy.deepcopy(originals[guard_name]), method)
            known = literal(guard.body[0].value)
            if known is not UNKNOWN and not bool(known):
                skipped.add((method, guard_name))
                continue
            impossible = truth(guard.body[0].value, {}) is False
            if impossible:
                guard_only.add((method, guard_name))
            names = (guard_name,) if impossible else (guard_name, version_name)
            for name in names:
                clone = guard if name == guard_name else specialize_function(copy.deepcopy(originals[name]), method)
                clone.name = name + '_' + method
                mappings[(method, name)] = clone.name
                clones.append(clone)

    class Wrapper(ast.NodeTransformer):
        def __init__(self, method):
            self.method = method

        def visit_If(self, node):
            calls = [n for n in ast.walk(node.test) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
            removed = any((self.method, call.func.id) in skipped for call in calls)
            retained = any((self.method, call.func.id) in guard_only for call in calls)
            if removed or retained:
                if node.orelse or not isinstance(node.test, ast.BoolOp) or not isinstance(node.test.op, ast.And):
                    raise ValueError('unexpected generated guard condition')
                if removed:
                    return []
                # Keep selected-version short-circuiting, guard argument order,
                # evaluation and exceptions. Only the impossible body disappears.
                node.body = [ast.Pass()]
            return self.generic_visit(node)

        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name) and (self.method, node.func.id) in mappings:
                node.func.id = mappings[(self.method, node.func.id)]
            return node

    output = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in originals:
            continue
        if isinstance(node, ast.FunctionDef) and node.name.startswith('hs_call_'):
            node = Wrapper(node.name[len('hs_call_'):]).visit(node)
        output.append(node)
    tree.body = [*clones, *output]
    return ast.unparse(ast.fix_missing_locations(preserve_suites(tree)))


def compile_groups(parent, structure, versions, ref, policy=None):
    bundle, _ = validate_program(parent)
    if parent['kind'] != 'original':
        raise ValueError('original program ancestry required')
    scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
    cells = [{'title': f'source-{i}', 'code': c['code']} for i, c in enumerate(python_cells(parent['responses']))]
    changed, graph = extract_cells(cells, structure, scope)
    changed[0]['code'] = specialized_prelude(graph, versions, policy, parent['max_episode_steps']) + '\n\n' + changed[0]['code']
    finish = next(json.loads(c['function']['arguments']) for r in parent['responses']
                  for c in r.get('tool_calls', []) if c['function']['name'] == 'finish')
    candidate = validate_candidate({'schema': SCHEMA, 'task': parent['task'], 'source_bundle_sha256': bundle['bundle_sha256'],
        'parent_policy_sha256': parent['source_policy_sha256'], 'cells': changed, 'finish': finish})
    return {'program': candidate_program(parent, candidate, ref), 'graph': seal(graph), 'versions': versions,
            'policy': policy or {'kind': 'none'},
            'scope': 'native method specialization with required suites, exit reachability, lexical binding retention and evaluated impossible guards; native validation unchanged'}
