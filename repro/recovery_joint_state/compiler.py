"""Compose one source-binding intervention with one endpoint-body intervention.

All arms pay for identical shadow observations. Static source/checkpoint indices
allocate counterfactual experiments; they are not learned deployment features.
"""
import ast
import copy

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_joint.compiler import validate_body, body_digest
from repro.recovery_memory.compiler import application as memory_application
from repro.recovery_rebinding.compiler import plan
from repro.recovery_refresh_learning.compiler import function_bodies, POLICIES


def sites(parent):
    """Map source statement indices to single-arm endpoint indices explicitly."""
    motions = plan(parent['responses'])['motions']
    index, result = 0, []
    for motion in motions:
        if motion['method'] != 'move_to':
            continue
        if motion['recipes']:
            result.append({**motion, 'checkpoint': index})
        index += 1
    return result


def application(parent, base, ref, *, statement=None, selected_roots=None,
                body=None, prefix_policy='simple', suffix_policy='simple'):
    if prefix_policy not in POLICIES or suffix_policy not in POLICIES:
        raise ValueError('unknown continuation policy')
    selected_roots = [] if selected_roots is None else selected_roots
    eligible = {s['statement']: s for s in sites(parent)}
    if statement is None:
        if selected_roots or body is not None or prefix_policy != suffix_policy:
            raise ValueError('reference requires no intervention and one continuation policy')
        checkpoint = None
    else:
        if type(statement) is not int or statement not in eligible:
            raise ValueError('joint probe requires a single-arm motion with a refresh slice')
        checkpoint = eligible[statement]['checkpoint']
    if body is not None:
        validate_body(body)
    motions = plan(parent['responses'])['motions']
    edits = [{'statement': m['statement'],
              'selected_roots': selected_roots if m['statement'] == statement else []}
             for m in motions if m['recipes']]
    app = memory_application(parent, base, ref, edits, endpoint=True)
    candidate = copy.deepcopy(app['program']['candidate'])
    header = ast.parse(candidate['cells'][0]['code'])
    names = ('pl_monitor', 'pl_repair')
    functions = {name: [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == name]
                 for name in names}
    if any(len(items) != 1 for items in functions.values()):
        raise ValueError('unique recovery functions required')
    def transport():
        return [ast.dump(n, include_attributes=False) for n in header.body
                if not (isinstance(n, ast.FunctionDef) and n.name in names)]
    original_transport = transport()
    monitor, repair = function_bodies(base, prefix_policy, suffix_policy, checkpoint, body)
    functions['pl_monitor'][0].body = monitor
    functions['pl_repair'][0].body = repair
    if transport() != original_transport:
        raise ValueError('native transport changed')
    candidate['cells'][0]['code'] = ast.unparse(ast.fix_missing_locations(header))

    # Insert a pre-commit boundary after shadow recomputation. This records the
    # same pre-treatment values for every mask; MEMORY_PATCH_EVENT records the
    # actual values after the selected commit. No observation or motion is added.
    blocks = iter(app['memory_interventions']['blocks'])
    logged = []
    for cell in candidate['cells'][1:]:
        tree, rebuilt = ast.parse(cell['code']), []
        for node in tree.body:
            rebuilt.append(node)
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'pl_memory_fresh'):
                block = next(blocks)
                source = block['statement']
                point = eligible.get(source, {}).get('checkpoint')
                event = ("print('JOINT_STATE_SITE ' + json.dumps({'statement': "+repr(source)+
                         ", 'checkpoint': "+repr(point)+", 'step': pl_clock[0], "
                         "'repair_invocations_before': pl_repair_count[0], "
                         "'before': pl_memory_before, 'fresh': pl_memory_fresh}, sort_keys=True))")
                rebuilt.extend(ast.parse(event).body)
                logged.append(source)
        tree.body = rebuilt
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
    if next(blocks, None) is not None or logged != [b['statement'] for b in app['memory_interventions']['blocks']]:
        raise ValueError('pre-commit log/source mapping differs')
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['joint_state_probe'] = {
        'schema': 'joint-program-physical-probe-v1', 'statement': statement, 'checkpoint': checkpoint,
        'selected_roots': selected_roots, 'prefix_policy': prefix_policy, 'suffix_policy': suffix_policy,
        'body_sha256': body_digest(body) if body is not None else None,
        'transport_sha256': digest(original_transport),
        'source_statements_sha256': app['memory_interventions']['source_statements_sha256'],
        'logged_sites': logged,
        'scope': 'Shadow-read, selected commit, original move, selected endpoint body, then unchanged continuation. '
                 'Static experimental allocation; no learned selector, deployment benefit or transfer claim.'}
    return app
