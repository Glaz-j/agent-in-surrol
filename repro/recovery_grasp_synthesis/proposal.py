"""Two executable recovery-body/applicability pairs; no silent output repair."""
import ast
import re

from repro.program_learning.diagnosis import obj, TEXT
from repro.program_learning.artifacts import digest
from repro.recovery_joint.compiler import validate_body
from repro.monitor_learning.compiler import validate_pair

ENTRY = obj({k: TEXT for k in ('id', 'rationale', 'monitor_expression', 'repair_body', 'failure_boundary')})
TOOL = {'type': 'function', 'function': {'name': 'submit_recovery_programs',
    'description': 'Submit two distinct executable local recovery bodies and their public-state applicability predicates.',
    'parameters': obj({'programs': {'type': 'array', 'minItems': 2, 'maxItems': 2, 'items': ENTRY}})}}

SYSTEM = '''Synthesize transferable robot recovery programs and applicability predicates.
Return exactly two distinct proposals through submit_recovery_programs. Each is
a local Python repair function BODY plus a pure Python monitor EXPRESSION. The
source program, motion arguments, binding policy, monitor locations, native
runtime, evaluator and 50-step episode horizon stay unchanged. Proposals are
unvalidated hypotheses until actual execution. Do not invent gains.

Both functions receive state, previous, result, target, gripper, arm, yaw, pitch,
tol, speed, cap, budget. state is a fresh public observation of the current arm;
previous is an earlier observation; result is the current move's public return;
budget is state.steps_left. The monitor runs after a source move and a fresh
state query. A true monitor invokes the body, at most twice per whole episode.
Source execution resumes after the body returns. It does not restart the source.
The repaired object and original target can differ in role: reaching a tip
position is not sufficient for attachment or task completion.

The body may use these arguments, robo, np, math, ordinary numeric/container
builtins and local variables. It must end with an explicit return result (or
another public Move), and can return earlier. No function/class definitions,
imports, globals/nonlocals, file/network access, private members, source-global
variables, compiler state, or names beginning pl_/ev_. Do not access task, seed,
success or solved. Do not dispatch on source names, variable names, fixed world
coordinates or an absolute episode clock. state.step may measure elapsed repair
steps; remaining budget is a legitimate applicability input. A local repair
cannot modify the source program's stored variables.

The pure monitor may use only its arguments, np/math and abs,min,max,float,int,
bool,len,list,tuple. It cannot query robo or change state. Prefer meaningful
conditions involving grasp attachment, relative geometry, move progress and
remaining budget. The body must also guard its own assumptions: it will be
tested under both your predicate and the supplied fixed comparator predicate.

Hard limits for each repair: at most 14 additional physical steps, and no action
after termination or exhaustion. Account for actual steps across all calls,
including both arms and gripper commands. Preserve enough remaining episode
budget for the original suffix; the reserve may adapt to the observed context.
All extra state queries and failed attempts are charged. Returning early from an
infeasible recovery is allowed; unchanged successful behavior is preferred to
pointless motion. Never declare success or call finish yourself.

PSM API (world units, world_scale units per metre):
robo.state(arm=0, step=-1) returns current State; use step=-1/default, not replay.
robo.move_to(xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None, tol=None,
             step_clip=None, max_steps=40) returns Move.
robo.set_gripper(close=True, *, arm=0, steps=4) returns Gripper.
robo.move_to_both(xyz0,gripper0,xyz1,gripper1,*,target_angle0=None,
                 target_angle1=None,tol=None,step_clip=None,max_steps=40) returns
a dual result with first/second Move fields. Both arms share the physical clock;
simultaneous steps count once, not the sum of their steps_used. A repair still
returns a single Move for the original operation's arm.
robo.n_arms and robo.world_scale are public. A move of one arm holds the other
arm's pose and jaw. Gripper -1 closes, +1 opens. set_gripper steps must be >=1.
The documented hard move cap is 0 < step_clip <= 0.01 * world_scale (10 mm).
The default is 0.004 * world_scale; tol defaults to 0.0002 * world_scale.
Never use a speed above the native cap. max_steps is a positive integer.
Public State: step,steps_left,arm,n_arms,world_scale,tip_pos,tip_euler,jaw_opening,
object_pos,object_yaw,grasp_point,achieved_goal,desired_goal,place_point,holding,
terminated,truncated. Position fields are length-three numeric tuples. holding
means a rigid grasp constraint; closing at the contact point can precede its
creation on lifting. object_yaw is the current object yaw; align from a distance
when necessary. Public Move: reached,final_dist,final_xyz,start_xyz,target_xyz,
steps_used,max_steps,terminated,truncated,angle_reached,angle_error. reached only
checks position. Gripper: steps_used,grasp_constraint,jaws_blocked,terminated,
truncated. Query current state between stages when contact/motion may change it.

Use relative geometry and executable multi-step behavior, not task-specific
numeric offsets memorized from examples. The matched branch may include complete
development continuations; no-outcome proposals receive the same code/API and
budget contract without execution labels. Neither branch may assume unseen
outcomes. Explain expected physical effects and likely failure boundaries.
'''


def validate_population(value):
    if type(value) is not dict or set(value) != {'programs'} or type(value['programs']) is not list or len(value['programs']) != 2:
        raise ValueError('exactly two recovery programs required')
    ids, bodies = [], []
    for entry in value['programs']:
        if type(entry) is not dict or set(entry) != set(ENTRY['properties']): raise ValueError('proposal fields differ')
        if any(not isinstance(v, str) or not v.strip() for v in entry.values()): raise ValueError('nonempty fields required')
        if not re.fullmatch('[a-z][a-z0-9_]{0,39}', entry['id']): raise ValueError('invalid program identifier')
        validate_body(entry['repair_body'])
        validate_pair({**entry, 'policy_rules': []})
        for n in ast.walk(ast.parse(entry['monitor_expression'], mode='eval')):
            if isinstance(n, ast.Attribute) and n.attr in ('task', 'seed', 'success', 'solved', 'step'):
                raise ValueError('monitor reads identity/evaluator')
        ids.append(entry['id']); bodies.append(digest(ast.dump(ast.parse(entry['repair_body']), include_attributes=False)))
    if len(set(ids)) != 2 or len(set(bodies)) != 2: raise ValueError('distinct identifiers and recovery bodies required')
    return value
