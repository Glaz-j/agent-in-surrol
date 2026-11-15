"""Probe a new physical recovery while retaining a fixed refresh continuation.

The checkpoint index allocates training experiments. It is not a transferable
deployment predicate. This compiler does not itself fit or deploy a selector.
"""
import ast
import copy

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_joint.compiler import validate_body, body_digest
from repro.recovery_rebinding.compiler import application as refresh_application

POLICIES = ('none', 'simple')


def function_bodies(base, prefix_policy, suffix_policy, checkpoint, body):
    """Return compiler-owned monitor/repair bodies without changing transport."""
    simple = base['pair']['repair_body']
    monitor = base['pair']['monitor_expression']
    selected = 'False' if checkpoint is None else 'index == '+str(checkpoint)
    before = 'True' if checkpoint is None else 'index < '+str(checkpoint)
    prefix = monitor if prefix_policy == 'simple' else 'False'
    suffix = monitor if suffix_policy == 'simple' else 'False'
    force = 'True' if body is not None else 'False'
    monitor_code = f'''index = pl_counter[0] - 1
if {selected}:
    decision = {force}
    policy = 'probe'
elif {before}:
    decision = bool({prefix})
    policy = {prefix_policy!r}
else:
    decision = bool({suffix})
    policy = {suffix_policy!r}
features = {{'reached': bool(result.reached), 'closed_jaw': bool(gripper < 0),
    'fresh_holding': bool(state.holding), 'cached_holding': bool(previous.holding),
    'remaining_fraction': budget / 50.0, 'two_arm_fraction': state.n_arms / 2.0,
    'fraction_cap_used': result.steps_used / max(1, cap),
    'residual_in_action_units': result.final_dist / max(0.000001, 0.01 * state.world_scale),
    'tip_to_grasp_in_action_units': float(np.linalg.norm(np.array(state.tip_pos)-np.array(state.grasp_point))) / max(0.000001, 0.01 * state.world_scale),
    'cached_age_fraction': max(0, previous.steps_left-budget) / 50.0,
    'repair_invocations_fraction': pl_repair_count[0] / 2.0}}
print('REFRESH_RECOVERY_SITE ' + json.dumps({{'checkpoint': index, 'step': state.step,
    'arm': arm, 'budget': budget, 'repair_invocations_before': pl_repair_count[0],
    'features': features, 'selected_for_probe': bool({selected}), 'policy': policy,
    'decision': bool(decision)}}, sort_keys=True))
return bool(decision)
'''
    repair = ast.parse('pl_refresh_index = pl_counter[0] - 1').body
    selections = [(selected, body, 'probe')] if body is not None else []
    selections.extend([(before, simple if prefix_policy == 'simple' else 'return result', prefix_policy),
                       ('True', simple if suffix_policy == 'simple' else 'return result', suffix_policy)])
    for condition, code, policy in selections:
        event = "print('REFRESH_RECOVERY_BODY ' + json.dumps({'checkpoint': pl_refresh_index, 'policy': "+repr(policy)+", 'body_sha256': "+repr(body_digest(code))+"}, sort_keys=True))"
        repair.append(ast.If(test=ast.parse(condition.replace('index', 'pl_refresh_index'), mode='eval').body,
                             body=ast.parse(event+'\n'+code).body, orelse=[]))
    return ast.parse(monitor_code).body, repair


def application(parent, base, ref, *, prefix_policy='simple', suffix_policy='simple',
                checkpoint=None, body=None):
    if prefix_policy not in POLICIES or suffix_policy not in POLICIES:
        raise ValueError('unknown continuation policy')
    if checkpoint is None:
        if body is not None or prefix_policy != suffix_policy:
            raise ValueError('reference requires a single policy and no replacement')
    elif type(checkpoint) is not int or checkpoint < 0:
        raise ValueError('nonnegative experimental checkpoint required')
    if body is not None:
        validate_body(body)
    app = refresh_application(parent, base['pair'], ref, mode='open_jaw', endpoint=True)
    points = sum(m['method'] == 'move_to' for m in app['binding_refresh']['plan']['motions'])
    if checkpoint is not None and checkpoint >= points:
        raise ValueError('checkpoint is outside the source single-arm motion sequence')
    candidate = copy.deepcopy(app['program']['candidate'])
    header = ast.parse(candidate['cells'][0]['code'])
    definitions = {name: [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == name]
                   for name in ('pl_monitor', 'pl_repair')}
    if any(len(v) != 1 for v in definitions.values()):
        raise ValueError('native recovery functions must be unique')
    def transport():
        return [ast.dump(n, include_attributes=False) for n in header.body
                if not (isinstance(n, ast.FunctionDef) and n.name in definitions)]
    original = transport()
    monitor, repair = function_bodies(base, prefix_policy, suffix_policy, checkpoint, body)
    definitions['pl_monitor'][0].body = monitor
    definitions['pl_repair'][0].body = repair
    if transport() != original:
        raise ValueError('probe changed native transport or physical budget')
    candidate['cells'][0]['code'] = ast.unparse(ast.fix_missing_locations(header))
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['refresh_recovery_probe'] = {
        'schema': 'fixed-refresh-continuation-probe-v1',
        'prefix_policy': prefix_policy, 'suffix_policy': suffix_policy, 'checkpoint': checkpoint,
        'replacement_body_sha256': body_digest(body) if body is not None else None,
        'baseline_body_sha256': body_digest(base['pair']['repair_body']),
        'baseline_monitor': base['pair']['monitor_expression'],
        'source_cells_sha256': digest(candidate['cells'][1:]),
        'transport_sha256': digest(original), 'static_single_move_sites': points,
        'scope': 'Paid fresh-state check after each eligible single-arm move. Experimental site indices are allocation only; no learned deployment or binding-write interface is claimed.'}
    return app
