"""Inline saved scalar heights into later motion targets without new actions.

All candidates are enumerated from source syntax, before native outcomes. This
is a restricted numeric-source rewrite with native parity still required.
"""
import ast
import copy
import json

from repro.program_learning.analysis import names, python_cells, root_name
from repro.program_learning.artifacts import digest, validate_program
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA, validate_candidate
from repro.recovery_suffix_context.dependencies import dependencies, robot_call, Unsupported


def source(parent):
    cells = python_cells(parent['responses'])
    trees = [ast.parse(c['code']) for c in cells]
    statements = [(ci, si, n) for ci, t in enumerate(trees) for si, n in enumerate(t.body)]
    return cells, trees, statements


def height_expression(node):
    """Arithmetic over saved numeric bindings with an explicit z-coordinate."""
    allowed = (ast.BinOp, ast.UnaryOp, ast.Name, ast.Subscript, ast.Constant,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub, ast.UAdd, ast.Load)
    if any(not isinstance(n, allowed) for n in ast.walk(node)):
        return False
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and (type(n.value) not in (int, float)):
            return False
        if isinstance(n, ast.Subscript) and not (isinstance(n.value, ast.Name)
                and isinstance(n.slice, ast.Constant) and type(n.slice.value) is int and n.slice.value in (0, 1, 2)):
            return False
    return any(isinstance(n, ast.Subscript) and n.slice.value == 2 for n in ast.walk(node))


def height_slots(statement):
    if not isinstance(statement, (ast.Assign, ast.Expr)):
        return []
    result = []
    for call in ast.walk(statement):
        if not robot_call(call) or call.func.attr not in ('move_to', 'move_to_both'):
            continue
        kw = {k.arg: k.value for k in call.keywords}
        for index, key in ((0, 'xyz'),) if call.func.attr == 'move_to' else ((0, 'xyz0'), (2, 'xyz1')):
            value = call.args[index] if len(call.args) > index else kw.get(key)
            if isinstance(value, (ast.List, ast.Tuple)) and len(value.elts) == 3:
                result.append((key, value))
    return result


def ordered_effects(node):
    """Evaluation-order API list for the straight-line numeric subset only."""
    if isinstance(node, ast.Call):
        result = ordered_effects(node.func)
        for argument in [*node.args, *[k.value for k in node.keywords]]:
            result += ordered_effects(argument)
        if robot_call(node):
            result.append(node.func.attr)
        return result
    if isinstance(node, (ast.If, ast.For, ast.While, ast.IfExp, ast.BoolOp, ast.FunctionDef,
                         ast.Lambda, ast.ListComp, ast.Try, ast.With)):
        raise ValueError('conditional_or_opaque_prefix')
    result = []
    for child in ast.iter_child_nodes(node):
        result += ordered_effects(child)
    return result


def stable_interval(statements, start, stop, protected):
    """Reject source writes, aliases and opaque effects that may change values."""
    # Include aliases formed before the saved expression. A later write through
    # either name must invalidate the stability premise, even if the alias was
    # created before this interval. Over-approximation is deliberate here.
    protected = set(protected)
    aliases = []
    for n in statements[:stop+1]:
        if not (isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)):
            continue
        value = n.value
        if isinstance(value, (ast.Name, ast.Subscript, ast.Attribute)):
            root = root_name(value)
            if root:
                aliases.append((n.targets[0].id, root))
        elif (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
                and isinstance(value.func.value, ast.Name) and value.func.value.id == 'np'
                and value.func.attr in ('asarray', 'array')
                and (value.func.attr == 'asarray' or value.keywords)):
            aliases.extend((n.targets[0].id, name) for name in names(value, ast.Load)-{'np'})
    for _ in aliases:
        for a, b in aliases:
            if {a, b} & protected:
                protected.update((a, b))
    bound = set().union(*(names(n, ast.Store) for n in statements[:start+1]))
    for index in range(start+1, stop+1):
        node = statements[index]
        if not isinstance(node, (ast.Assign, ast.Expr)):
            return {'statement': index, 'reason': 'compound_interval'}
        writes = {root_name(n) for n in ast.walk(node)
                  if isinstance(n, (ast.Name, ast.Subscript, ast.Attribute)) and isinstance(n.ctx, ast.Store)}
        if writes & protected:
            return {'statement': index, 'reason': 'protected_value_written'}
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                return {'statement': index, 'reason': 'multiple_assignment'}
            if isinstance(node.value, ast.Name) and node.value.id in protected:
                return {'statement': index, 'reason': 'possible_mutable_alias'}
            if any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                   and isinstance(n.func.value, ast.Name) and n.func.value.id == 'np'
                   and n.func.attr in ('asarray', 'array') and (n.func.attr == 'asarray' or n.keywords)
                   and names(n, ast.Load) & protected for n in ast.walk(node.value)):
                return {'statement': index, 'reason': 'possible_array_view'}
        value = node.value
        env = {name: frozenset() for name in bound}
        try:
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == 'print':
                if value.keywords:
                    raise Unsupported('unknown_print_arguments')
                for argument in value.args:
                    dependencies(argument, env)
            else:
                dependencies(value, env)
        except Unsupported as exc:
            return {'statement': index, 'reason': str(exc)}
        bound |= names(node, ast.Store)
    return None


def inventory(parent):
    _, _, locations = source(parent); nodes = [v[2] for v in locations]
    candidates = []
    for definition, node in enumerate(nodes):
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and height_expression(node.value)):
            continue
        name = node.targets[0].id
        uses = [{'statement': index, 'slot': key} for index in range(definition+1, len(nodes))
                for key, target in height_slots(nodes[index])
                if isinstance(target.elts[2], ast.Name) and target.elts[2].id == name]
        row = {'id': 'height-'+str(len(candidates)), 'definition': definition, 'binding': name,
               'expression': ast.unparse(node.value), 'uses': uses,
               'expression_inputs': sorted(names(node.value, ast.Load)), 'status': 'ineligible'}
        if not uses:
            row['reason'] = 'no_later_explicit_target_z_use'
        else:
            obstruction = stable_interval(nodes, definition, uses[-1]['statement'], set(row['expression_inputs']) | {name})
            if obstruction:
                row.update(reason='unproven_value_stability', obstruction=obstruction)
            else:
                try:
                    effect_prefix = [e for n in nodes[:uses[0]['statement']] for e in ordered_effects(n)]
                except ValueError as exc:
                    row.update(reason=str(exc))
                else:
                    row.update(status='eligible', boundary=uses[0]['statement'], effect_prefix=effect_prefix,
                               effect_index=len(effect_prefix))
        candidates.append(row)
    return {'candidates': candidates, 'no_candidate_reason': None if candidates else 'no_saved_scalar_height_definition',
            'source_ast_sha256': digest([ast.dump(n, include_attributes=False) for n in nodes])}


def construct(parent, choice, ref):
    expected = next((c for c in inventory(parent)['candidates'] if c['id'] == choice['id']), None)
    if expected != choice or choice['status'] != 'eligible':
        raise ValueError('exact eligible source-derived allocation required')
    cells, trees, locations = source(parent)
    original = [ast.dump(n, include_attributes=False) for _, _, n in locations]
    expression = locations[choice['definition']][2].value
    replacements = 0
    for allocation in choice['uses']:
        _, _, statement = locations[allocation['statement']]
        matches = [target for key, target in height_slots(statement) if key == allocation['slot']
                   and isinstance(target.elts[2], ast.Name) and target.elts[2].id == choice['binding']]
        if len(matches) != 1:
            raise ValueError('unique allocated target coordinate required')
        matches[0].elts[2] = copy.deepcopy(expression); replacements += 1
    changed = [i for i, (_, _, n) in enumerate(locations) if ast.dump(n, include_attributes=False) != original[i]]
    if changed != sorted({r['statement'] for r in choice['uses']}):
        raise ValueError('unallocated source statement changed')
    # Reverse exactly the allocated expressions and compare every source node.
    restored = copy.deepcopy(trees)
    for allocation in choice['uses']:
        ci, si, _ = locations[allocation['statement']]
        target = next(t for key, t in height_slots(restored[ci].body[si]) if key == allocation['slot'])
        target.elts[2] = ast.Name(id=choice['binding'], ctx=ast.Load())
    if [ast.dump(n, include_attributes=False) for t in restored for n in t.body] != original:
        raise ValueError('source restoration audit failed')
    bundle, _ = validate_program(parent)
    finishes = [json.loads(call['function']['arguments']) for r in parent['responses'] for call in r.get('tool_calls', [])
                if call.get('function', {}).get('name') == 'finish']
    if len(finishes) != 1:
        raise ValueError('one unchanged original finish required')
    candidate = validate_candidate({'schema': SCHEMA, 'task': parent['task'],
        'source_bundle_sha256': bundle['bundle_sha256'], 'parent_policy_sha256': parent['source_policy_sha256'],
        'cells': [{'title': 'source_cell_'+str(i), 'code': ast.unparse(ast.fix_missing_locations(t))}
                  for i, t in enumerate(trees)], 'finish': finishes[0]})
    program = candidate_program(parent, candidate, ref)
    return {'program': program, 'allocation': choice, 'replacements': replacements,
        'source_prefix_ast_sha256': digest(original[:choice['boundary']]),
        'source_restoration_verified': True, 'new_robot_calls': 0,
        'scope': 'Saved scalar target heights are inlined at all allocated future uses; source definitions, other statements, cells and finish are retained. Native parity is not yet established.'}
