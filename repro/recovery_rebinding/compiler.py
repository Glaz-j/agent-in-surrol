"""Re-evaluate observation-derived bindings before source motion statements.

This is an intentionally simple baseline, not a learned recovery algorithm.
It can refresh intentional reference values as well as stale observations.
Only a reviewed straight-line numeric/observation recipe subset is supported;
unsupported slices fail compilation instead of silently dropping statements.
"""
import ast
import copy

from repro.program_learning.analysis import analyze, python_cells, root_name
from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.monitor_learning.compiler import compile_pair

MODES = ('none', 'all', 'open_jaw')
MOVES = ('move_to', 'move_to_both')


def motion_calls(statement):
    return [n for n in ast.walk(statement) if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
            and n.func.value.id == 'robo' and n.func.attr in MOVES]


def recipe_allowed(node):
    if not isinstance(node, ast.Assign) or len(node.targets) != 1:
        return False
    target = node.targets[0]
    if not (isinstance(target, ast.Name) or isinstance(target, ast.Subscript)
            and isinstance(target.value, ast.Name) and isinstance(target.slice, ast.Constant)
            and type(target.slice.value) is int):
        return False
    if isinstance(node.value, ast.Name):
        return False  # Mutable alias rebinding is outside this simple baseline.
    for n in ast.walk(node):
        if isinstance(n, (ast.Lambda, ast.NamedExpr, ast.ListComp, ast.SetComp, ast.DictComp,
                          ast.GeneratorExp, ast.Await, ast.Yield)):
            return False
        if isinstance(n, ast.Attribute) and (n.attr.startswith('_') or n.attr in ('task', 'seed', 'success')):
            return False
        if isinstance(n, ast.Call):
            f = n.func
            state_call = (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                          and f.value.id == 'robo' and f.attr == 'state'
                          and len(n.args) <= 1 and all(k.arg == 'arm' for k in n.keywords))
            array_call = (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                          and f.value.id == 'np' and f.attr in ('array', 'asarray', 'copy'))
            math_call = (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                         and f.value.id == 'math' and f.attr in ('sin', 'cos', 'sqrt', 'atan2', 'radians'))
            builtin = isinstance(f, ast.Name) and f.id in ('float', 'int', 'min', 'max', 'abs', 'list', 'tuple')
            if not (state_call or array_call or math_call or builtin):
                return False
            if any(k.arg is None for k in n.keywords) or any(isinstance(a, ast.Starred) for a in n.args):
                return False
    return True


def plan(responses):
    graph = analyze(responses)
    nodes = graph['nodes']
    incoming = {n['id']: [] for n in nodes}
    for edge in graph['edges']:
        if edge['kind'] == 'read_after_write': incoming[edge['consumer']].append(edge['producer'])
    statements = [node for cell in python_cells(responses) for node in ast.parse(cell['code']).body]
    result = []
    for i, statement in enumerate(statements):
        calls = motion_calls(statement)
        if not calls: continue
        if not isinstance(statement, (ast.Expr, ast.Assign)) or len(calls) != 1:
            raise ValueError('refresh baseline requires one unconditional move per source statement')
        ancestors, pending = set(), list(incoming[i])
        while pending:
            j = pending.pop()
            if j not in ancestors:
                ancestors.add(j)
                pending.extend(incoming[j])
        affected = set()
        for j in sorted(ancestors):
            observes = any(c['method'] == 'state' and c['kind'] == 'observe' for c in nodes[j]['calls'])
            if observes or any(k in affected for k in incoming[j]):
                if not recipe_allowed(statements[j]):
                    raise ValueError('unsupported observation-dependent refresh recipe at statement '+str(j))
                affected.add(j)
        result.append({'statement': i, 'recipes': sorted(affected),
                       'method': calls[0].func.attr,
                       'refreshed_bindings': sorted({name for j in affected for name in nodes[j]['writes']})})
    return {'schema': 'observation-binding-refresh-plan-v1', 'source_graph_sha256': digest(graph),
            'motions': result, 'scope': 'Syntactic observation-derived recipes, not proven invalid bindings.'}


def jaw_expression(call):
    keywords = {k.arg: k.value for k in call.keywords}
    slots = ((1, 'gripper'),) if call.func.attr == 'move_to' else ((1, 'gripper0'), (3, 'gripper1'))
    values = []
    for index, key in slots:
        value = call.args[index] if len(call.args) > index else keywords.get(key)
        if value is None: raise ValueError('explicit commanded jaw required for guarded refresh')
        # The guard is deliberately restricted to literal commands. Do not
        # evaluate a source expression twice or infer its physical intention.
        try: number = ast.literal_eval(value)
        except (ValueError, TypeError): raise ValueError('guarded refresh needs literal jaw commands')
        if type(number) not in (int, float): raise ValueError('numeric jaw command required')
        values.append(number > 0)
    return ast.Constant(any(values))


def application(parent, base_pair, ref, *, mode='none', endpoint=False):
    if mode not in MODES: raise ValueError('unknown binding refresh mode')
    pair = copy.deepcopy(base_pair)
    pair['id'] = 'binding_'+mode+('_endpoint' if endpoint else '')
    pair['policy_rules'] = []
    pair['rationale'] = 'Unchanged source action parameters; explicit binding refresh and/or bounded endpoint continuation.'
    pair['failure_boundary'] = 'Refresh may overwrite intentional reference geometry; no learned applicability or new capability is claimed.'
    app = compile_pair(parent, pair, 'always' if endpoint else 'never', ref)
    refresh = plan(parent['responses'])
    candidate = copy.deepcopy(app['program']['candidate'])
    cells = candidate['cells']
    original_statements = [n for cell in python_cells(parent['responses']) for n in ast.parse(cell['code']).body]
    instrumented = [n for cell in cells[1:] for n in ast.parse(cell['code']).body]
    if len(original_statements) != len(instrumented): raise ValueError('source statement mapping changed')
    lookup = {r['statement']: r for r in refresh['motions']}
    inserted, original_index = [], 0
    for cell in cells[1:]:
        tree = ast.parse(cell['code'])
        rebuilt = []
        for node in tree.body:
            item = lookup.get(original_index)
            if mode != 'none' and item and item['recipes']:
                recipe = [copy.deepcopy(instrumented[j]) for j in item['recipes']]
                enabled = True
                if mode == 'open_jaw':
                    condition = jaw_expression(motion_calls(original_statements[original_index])[0])
                    enabled = condition.value
                    recipe = [ast.If(test=condition, body=recipe, orelse=[])]
                rebuilt.extend(recipe)
                inserted.append({**item, 'guard_enabled_by_literal_command': enabled})
            rebuilt.append(node)
            original_index += 1
        tree.body = rebuilt
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['binding_refresh'] = {'mode': mode, 'endpoint': endpoint, 'plan': refresh, 'inserted': inserted,
        'source_action_edits': [], 'task_or_seed_dispatch': False,
        'source_scope': 'Only the original source observation/assignment recipes are re-executed.',
        'endpoint_scope': 'Existing two-invocation, six-step endpoint continuation; native horizon unchanged.'}
    return app
