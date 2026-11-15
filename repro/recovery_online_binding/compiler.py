"""Deploy fixed binding controls without a reference trajectory or site allocator.

This is a comparator and interface validation, not a learned semantic policy.
The decision receives only current snapshots, structural masks and public time.
"""
import ast
import copy

from repro.program_learning.analysis import python_cells
from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_memory.compiler import application as memory_application
from repro.recovery_rebinding.compiler import plan, motion_calls, jaw_expression
from repro.recovery_joint_state.study import direct_positions

ARMS = ('none', 'partial', 'full', 'open_jaw')

# Kept as a pure function so decision replay and source instrumentation can be
# tested without a simulator. Site indices, task labels and seeds are absent.
RUNTIME = '''
pl_online_used = 0
def pl_online_decide(before, fresh, direct, roots, single, open_command, step, scale, used):
    distances = []
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError('positive public world scale required')
    for name in direct:
        a = np.asarray(before[name], dtype=float)
        b = np.asarray(fresh[name], dtype=float)
        if a.shape != (3,) or b.shape != (3,) or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
            raise ValueError('finite direct-position vectors required')
        distances.append(float(np.linalg.norm(a-b))/scale)
    distance = max(distances, default=0.0)
    eligible = bool(single and direct and len(direct) < len(roots) and distance >= 0.001 and step < HORIZON_LITERAL)
    trigger = bool(eligible and used == 0)
    if MODE_LITERAL == 'open_jaw':
        trigger = bool(open_command and step < HORIZON_LITERAL)
        selected = list(roots) if trigger else []
    elif MODE_LITERAL == 'partial':
        selected = list(direct) if trigger else []
    elif MODE_LITERAL == 'full':
        selected = list(roots) if trigger else []
    else:
        selected = []
    return selected, trigger, distance
'''


def runtime(mode, horizon):
    if mode not in ARMS or type(horizon) is not int or horizon <= 0:
        raise ValueError('known online control and positive native horizon required')
    return RUNTIME.replace('MODE_LITERAL', repr(mode)).replace('HORIZON_LITERAL', str(horizon))


def log_payload(node, prefix):
    if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name) and node.value.func.id == 'print'
            and len(node.value.args) == 1):
        return None
    text = node.value.args[0]
    if not (isinstance(text, ast.BinOp) and isinstance(text.left, ast.Constant) and text.left.value == prefix+' '):
        return None
    return text.right.args[0]


def application(parent, base, ref, mode):
    if mode not in ARMS:
        raise ValueError('unknown online control')
    original = [n for c in python_cells(parent['responses']) for n in ast.parse(c['code']).body]
    if any(isinstance(n, ast.Name) and n.id.startswith('pl_online_') for s in original for n in ast.walk(s)):
        raise ValueError('source conflicts with online namespace')
    motions = [m for m in plan(parent['responses'])['motions'] if m['recipes']]
    app = memory_application(parent, base, ref,
        [{'statement': m['statement'], 'selected_roots': []} for m in motions], endpoint=True)
    scaffold = app.pop('memory_interventions')
    blocks = []
    for motion, block in zip(motions, scaffold['blocks']):
        if motion['statement'] != block['statement']:
            raise ValueError('source mapping differs')
        blocks.append({**block, 'direct_roots': direct_positions(parent, motion),
            'single': motion['method'] == 'move_to',
            'open_command': jaw_expression(motion_calls(original[motion['statement']])[0]).value})
    candidate = copy.deepcopy(app['program']['candidate'])
    old_header = candidate['cells'][0]['code']
    candidate['cells'][0]['code'] += '\n'+runtime(mode, parent['max_episode_steps'])
    iterator = iter(blocks)
    current = None
    changed = 0
    for cell in candidate['cells'][1:]:
        tree, body = ast.parse(cell['code']), []
        for node in tree.body:
            body.append(node)
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'pl_memory_fresh'):
                current = next(iterator)
                roots = current['available_roots']
                decision = ('pl_online_selected, pl_online_trigger, pl_online_distance = pl_online_decide('
                    'pl_memory_before, pl_memory_fresh, '+repr(current['direct_roots'])+', '+repr(roots)+', '+
                    repr(current['single'])+', '+repr(current['open_command'])+', pl_clock[0], robo.world_scale, pl_online_used)\n'
                    "print('ONLINE_BINDING_SITE ' + json.dumps({'statement': "+str(current['statement'])+
                    ", 'step': pl_clock[0], 'used_before': pl_online_used, 'trigger': pl_online_trigger, "
                    "'distance_m': pl_online_distance}, sort_keys=True))\n"
                    'pl_online_used += int(pl_online_trigger)')
                body.extend(ast.parse(decision).body)
                for i, name in enumerate(roots):
                    body.extend(ast.parse('if '+repr(name)+' in pl_online_selected:\n    '+name+' = pl_memory_shadow_'+str(i)).body)
            payload = log_payload(node, 'MEMORY_PATCH_EVENT')
            if payload is not None:
                if current is None:
                    raise ValueError('binding snapshot without a decision')
                for i, key in enumerate(payload.keys):
                    if key.value == 'selected_roots':
                        payload.values[i] = ast.Name(id='pl_online_selected', ctx=ast.Load())
                        changed += 1
                current = None
        tree.body = body
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
    if current is not None or next(iterator, None) is not None or changed != len(blocks):
        raise ValueError('incomplete online instrumentation')
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['online_binding'] = {'schema': 'online-fixed-binding-v1', 'mode': mode, 'blocks': blocks,
        'native_header_sha256': digest(old_header),
        'source_statements_sha256': scaffold['source_statements_sha256'],
        'threshold_m': .001, 'max_triggered_sites': None if mode == 'open_jaw' else 1,
        'scope': 'Fixed online comparator; source indices are logging only. No reference trajectory, fault time, '
                 'task/seed labels, future trace or final outcome enters the decision. Simple endpoint recovery stays enabled.'}
    return app
