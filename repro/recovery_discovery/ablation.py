"""Factor the frozen winning program without changing the native executor."""
import copy

from repro.adaptive_monitor.engine import NO_CUT
from repro.monitor_learning.compiler import validate_pair
from repro.boundary_learning.compiler import validate_rule
from scripts.run_monitor_factorial import NONE, FIXED

ARMS = ('original', 'instrumented_original', 'actions_only', 'recovery_only', 'full', 'simple',
        'actions_simple', 'full_simple_body', 'full_original_layout', 'full_uniform_layout')

SIMPLE_MONITOR = ('bool(result is not None and target is not None and not result.reached '
                  'and state.arm == arm and not state.terminated and not state.truncated '
                  'and not result.terminated and not result.truncated and budget > 0)')
SIMPLE_REPAIR = '''if result is None or target is None or result.reached or result.terminated or result.truncated:
    return result
if state.terminated or state.truncated or state.arm != arm or budget < 1:
    return result
steps = min(6, int(budget))
result = robo.move_to(target, gripper=gripper, arm=arm, target_yaw=yaw, target_pitch=pitch, tol=tol, step_clip=speed, max_steps=steps)
return result'''


def variants(winner):
    """Each field difference is explicit; no outcome is used to build an arm."""
    validate_pair(winner['pair'])
    validate_rule(winner['layout'])
    plans = {'original': {'candidate': None, 'policy': None}}
    for arm in ARMS[1:]:
        candidate = copy.deepcopy(winner)
        pair = candidate['pair']
        policy = copy.deepcopy(FIXED)
        if arm in ('instrumented_original', 'actions_only'):
            candidate['layout'] = copy.deepcopy(NO_CUT)
            pair['monitor_expression'], pair['repair_body'] = 'False', 'return result'
            policy = copy.deepcopy(NONE)
        if arm in ('instrumented_original', 'recovery_only', 'simple'):
            pair['policy_rules'] = []
        if arm in ('simple', 'actions_simple'):
            pair['monitor_expression'], pair['repair_body'] = SIMPLE_MONITOR, SIMPLE_REPAIR
        if arm == 'full_simple_body':
            pair['repair_body'] = SIMPLE_REPAIR
        if arm == 'full_original_layout':
            candidate['layout'] = copy.deepcopy(NO_CUT)
        if arm == 'full_uniform_layout':
            candidate['layout'] = {'priority_expression': '1',
                                   'max_new_boundaries': winner['layout']['max_new_boundaries']}
        validate_pair(pair)
        validate_rule(candidate['layout'])
        plans[arm] = {'candidate': candidate, 'policy': policy}
    return plans
