"""Generated control/monitor/repair pairs with execution-feedback revision."""
from repro.program_learning.diagnosis import obj,TEXT
from repro.operator_learning.proposal import RULE
from .compiler import validate_pair

PAIR=obj({'id':TEXT,'rationale':TEXT,'policy_rules':{'type':'array','minItems':0,'maxItems':4,'items':RULE},
    'monitor_expression':TEXT,'repair_body':TEXT,'failure_boundary':TEXT})
TOOL={'type':'function','function':{'name':'submit_monitor_pairs',
    'description':'Submit two executable control/monitor/repair candidates.',
    'parameters':obj({'pairs':{'type':'array','minItems':2,'maxItems':2,'items':PAIR}})}}
SYSTEM='''Design TWO distinct executable control/monitor/repair pairs for native SurRoL PSM programs.
The control program remains the supplied source code except for your optional local AST policy_rules.
Rules use before/after public robo CALL expressions with CAP_ expression-role variables; repeated roles
must match exactly. Positional arguments match exactly, keyword patterns match a subset, other keywords
are preserved. after must keep the same public method and matched keyword names. capture_types covers
every role with expression, pure_expression (no calls), number (numeric literal), or name. selection is
first, last or all lexical matching sites across cells; lexical order is not dynamic execution order.
Policy rules may change execution parameters. Do not use task IDs, seeds, scene constants, private fields,
file access, resets or a replacement success predicate. Native 50-step task horizons stay unchanged.

The runtime wraps move_to endpoints. Before paying for an observation it sees the public Move result
and the last state that source code actually queried, with its age. The allocator can continue or check.
On check it pays for robo.state(arm), then evaluates your monitor_expression. This expression receives:
state (new paid public State), previous (cached State), result (Move), target, gripper, arm, yaw, pitch,
tol, speed, cap (original max_steps), budget (actual remaining native steps), np and math. It returns bool.
The monitor may use pure arithmetic/np/math, but cannot call robo or mutate anything. A true result triggers
repair_body, which is an ordinary Python function BODY with the SAME inputs and access to robo. It must
end with return result or another native Move object. Do not define helpers, classes, imports or globals.
No pl_ names: these belong to the runtime. At most two repair invocations per episode are allowed.
Use bounded public actions and leave enough steps for the remaining program. Repair cannot reset the scene.
All state queries, repair steps and failures are charged. A post-repair state query synchronizes the cache.
The native success predicate is independent of your monitor, and finish prose does not affect success.
No arbitrary model call or camera sensing is available in this first PSM observation-pathway pilot.

Round 0 should propose alternatives grounded in the provided source programs and public failure evidence.
Round 1 receives actual counterfactual failures, unnecessary interventions, observation costs and fitted
allocation performance. Revise BOTH the control/repair behavior and monitor where evidence warrants it;
do not merely rename candidates. Describe the change and applicability limits in rationale/failure_boundary.
The same candidate pair is tested across all supplied programs and physical perturbations, not dispatched
by task name. A failed or inapplicable candidate is retained as a negative result. Do not claim success in prose.
'''


def validate_population(value,used_ids=()):
    if type(value) is not dict or set(value)!={'pairs'} or len(value['pairs'])!=2:raise ValueError('two pairs required')
    ids=[p['id'] for p in value['pairs']]
    if len(set(ids))!=2 or set(ids)&set(used_ids):raise ValueError('pair ids reused')
    for p in value['pairs']:validate_pair(p)
    if all(value['pairs'][0][k]==value['pairs'][1][k] for k in ('policy_rules','monitor_expression','repair_body')):
        raise ValueError('identical candidate pairs')
    return value
