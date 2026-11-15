"""Recompute a dependency slice in shadow variables and commit selected roots.

Static site/name selections allocate experiments; they are not learned transfer
rules. Every selection, including an empty one, pays for the same fresh slice.
The selected roots receive values from the full shadow recomputation, not an
order-dependent sequence of partial writes into the original program.
"""
import ast
import copy

from repro.program_learning.analysis import python_cells, root_name, Alpha
from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_rebinding.compiler import application as baseline_application, plan, recipe_allowed


def checked_slice(statements, recipes):
    if recipes != sorted(set(recipes)) or not recipes:
        raise ValueError('ordered nonempty recipe required')
    roots = {root_name(statements[i].targets[0]) for i in recipes
             if isinstance(statements[i], ast.Assign)}
    initialized, observations = set(), {}
    for i in recipes:
        node = statements[i]
        if not recipe_allowed(node): raise ValueError('unreviewed refresh recipe')
        target = node.targets[0]
        name = root_name(target)
        reads = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        if isinstance(target, ast.Subscript): reads.add(name)
        if (reads & roots)-initialized:
            raise ValueError('shadow recipe reads a root before assigning its independent value')
        for call in (n for n in ast.walk(node) if isinstance(n, ast.Call)):
            if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name) and call.func.value.id == 'np':
                if call.func.attr == 'asarray': raise ValueError('asarray may retain an external mutable alias')
                if call.func.attr == 'array':
                    if len(call.args) != 1 or any(k.arg not in ('dtype', 'copy') for k in call.keywords):
                        raise ValueError('only reviewed independent numeric array construction supported')
                    for keyword in call.keywords:
                        if keyword.arg == 'copy' and not (isinstance(keyword.value, ast.Constant) and keyword.value.value is True):
                            raise ValueError('shadow arrays must not disable copying')
        if isinstance(target, ast.Name):
            value = node.value
            observations[name] = bool(isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
                and isinstance(value.func.value, ast.Name) and value.func.value.id == 'robo' and value.func.attr == 'state')
            initialized.add(name)
        elif name not in initialized:
            raise ValueError('indexed shadow write lacks an independent initial binding')
    return sorted(roots), observations


def snapshot_expression(name, observation):
    if observation:
        fields = ('step', 'steps_left', 'arm', 'n_arms', 'holding', 'tip_pos', 'tip_euler',
                  'jaw_opening', 'object_pos', 'object_yaw', 'grasp_point', 'desired_goal', 'place_point')
        return '{'+', '.join(repr(k)+': '+name+'.'+k for k in fields)+'}'
    return 'np.asarray('+name+', dtype=float).tolist()'


def shadow_block(original, instrumented, recipes, selected, statement):
    roots, observations = checked_slice(original, recipes)
    if type(selected) is not list or selected != sorted(set(selected)) or not set(selected) <= set(roots):
        raise ValueError('explicit unique selected roots from this slice required')
    mapping = {name: 'pl_memory_shadow_'+str(i) for i, name in enumerate(roots)}
    before = '{'+', '.join(repr(name)+': '+snapshot_expression(name, observations[name]) for name in roots)+'}'
    fresh = '{'+', '.join(repr(name)+': '+snapshot_expression(mapping[name], observations[name]) for name in roots)+'}'
    nodes = ast.parse('pl_memory_before = '+before).body
    nodes.extend(Alpha(mapping).visit(copy.deepcopy(instrumented[i])) for i in recipes)
    nodes.extend(ast.parse('pl_memory_fresh = '+fresh).body)
    for name in selected:
        nodes.extend(ast.parse(name+' = '+mapping[name]).body)
    event = ('print("MEMORY_PATCH_EVENT " + json.dumps({"statement": '+str(statement)+
             ', "selected_roots": '+repr(selected)+', "before": pl_memory_before, "fresh": pl_memory_fresh, "after": '+before+'}, sort_keys=True))')
    nodes.extend(ast.parse(event).body)
    return nodes, {'statement': statement, 'recipes': recipes, 'available_roots': roots,
                   'selected_roots': selected, 'observation_roots': sorted(k for k,v in observations.items() if v)}


def application(parent, base, ref, edits, *, endpoint=True):
    if type(edits) is not list or not edits:
        raise ValueError('nonempty explicit site interventions required')
    lookup = {}
    for edit in edits:
        if type(edit) is not dict or set(edit) != {'statement', 'selected_roots'} or type(edit['statement']) is not int:
            raise ValueError('explicit statement/selected_roots intervention required')
        if edit['statement'] in lookup: raise ValueError('duplicate intervention site')
        lookup[edit['statement']] = edit['selected_roots']
    original = [n for c in python_cells(parent['responses']) for n in ast.parse(c['code']).body]
    if any(isinstance(n, ast.Name) and n.id.startswith('pl_memory_') for s in original for n in ast.walk(s)):
        raise ValueError('source conflicts with shadow-variable namespace')
    recipes = {m['statement']: m['recipes'] for m in plan(parent['responses'])['motions']}
    if not set(lookup) <= set(recipes): raise ValueError('site is not an original motion statement')
    app = baseline_application(parent, base['pair'], ref, mode='none', endpoint=endpoint)
    candidate = copy.deepcopy(app['program']['candidate'])
    instrumented = [n for c in candidate['cells'][1:] for n in ast.parse(c['code']).body]
    if len(instrumented) != len(original): raise ValueError('original statement mapping differs')
    index, blocks, retained = 0, [], []
    for cell in candidate['cells'][1:]:
        tree, body = ast.parse(cell['code']), []
        for node in tree.body:
            if index in lookup:
                added, metadata = shadow_block(original, instrumented, recipes[index], lookup[index], index)
                body.extend(added)
                blocks.append(metadata)
            body.append(node)
            retained.append(ast.dump(node, include_attributes=False))
            index += 1
        tree.body = body
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
    if retained != [ast.dump(n, include_attributes=False) for n in instrumented]:
        raise ValueError('original source statement changed')
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['memory_interventions'] = {'schema': 'shadow-binding-commit-v1', 'blocks': blocks,
        'source_statements_sha256': digest(retained), 'endpoint_continuation': endpoint,
        'scope': 'Static experimental sites/binding names, not deployment features or learned transfer. '
                 'All shadow observations are paid even for an empty commit; cache updates are shared by paired variants.'}
    return app
