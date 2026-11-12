"""Native Python cell boundaries for real, paid runtime interventions.

The initial implementation uses the PSM public interface. It preserves source
cell contents and variables, with additional observations only on an explicitly
selected intervention. It never resumes a Python stack from a physics snapshot.
"""
import ast
import copy
import json
import textwrap

from repro.monitor_learning.compiler import compile_pair
from repro.program_learning.artifacts import validate_program
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate


BOUNDARY_RUNTIME='''
ev_last = [None for i in range(robo.n_arms)]
ev_arm = [0]
ev_action = ['none']
ev_terminal = [False]

def ev_snapshot(index):
    available = ev_last[ev_arm[0]] is not None
    features = []
    cached = None
    move = None
    remaining = 0
    arm = 0
    if available:
        result, target, gripper, arm, yaw, pitch, tol, speed, cap = ev_last[ev_arm[0]]
        previous = pl_cache[arm]
        available = previous is not None
        if available:
            age = max(0, pl_clock[0] - pl_cache_clock[arm])
            remaining = max(0, previous.steps_left - age)
            features = [float(result.reached), min(2.0, result.steps_used / max(1, cap)), min(10.0, result.final_dist / max(0.000001, 0.01 * robo.world_scale)), float(gripper < 0), float(previous.holding), min(1.0, age / 50.0), min(1.0, remaining / 50.0), robo.n_arms / 2.0, float(ev_action[0] == 'grip')]
            cached = {'step':previous.step, 'steps_left':previous.steps_left, 'arm':previous.arm, 'holding':previous.holding, 'tip_pos':previous.tip_pos, 'grasp_point':previous.grasp_point, 'object_pos':previous.object_pos, 'desired_goal':previous.desired_goal, 'achieved_goal':previous.achieved_goal, 'world_scale':previous.world_scale, 'place_point':previous.place_point}
            move = {'reached':result.reached, 'final_dist':result.final_dist, 'target_xyz':result.target_xyz, 'final_xyz':result.final_xyz, 'steps_used':result.steps_used, 'max_steps':result.max_steps}
    allowed = bool(available and not ev_terminal[0] and remaining > 0 and ev_action[0] != 'both')
    print('EVOLUTION_CHECKPOINT ' + json.dumps({'index':index, 'step':pl_clock[0], 'features':features, 'allowed':allowed, 'remaining':remaining, 'arm':arm, 'last_action':ev_action[0], 'cached_state':cached, 'last_move':move}, sort_keys=True))

def ev_intervene(action):
    result, target, gripper, arm, yaw, pitch, tol, speed, cap = ev_last[ev_arm[0]]
    previous = pl_cache[arm]
    before = pl_clock[0]
    state = previous
    if action == 'check' or action == 'refresh':
        state = pl_observe(arm)
    if action == 'refresh':
        for other in range(robo.n_arms):
            if other != arm:
                pl_observe(other)
    age = max(0, pl_clock[0] - state.step)
    budget = max(0, state.steps_left - age)
    fired = action == 'repair' or pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget)
    repaired = False
    if fired and budget > 0 and not state.terminated and not state.truncated and pl_repair_count[0] < 2:
        pl_repair_count[0] += 1
        result = pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget)
        after = pl_observe(arm)
        ev_terminal[0] = bool(after.terminated or after.truncated)
        ev_last[arm] = [result, target, gripper, arm, yaw, pitch, tol, speed, cap]
        repaired = True
    print('EVOLUTION_INTERVENTION ' + json.dumps({'action':action, 'fired':bool(fired), 'repair_invoked':repaired, 'steps':pl_clock[0]-before}, sort_keys=True))
'''


def compile_boundaries(parent,pair,proposal_ref):
    base=compile_pair(parent,pair,'never',proposal_ref)
    candidate=copy.deepcopy(base['program']['candidate'])
    cells=candidate['cells'];tree=ast.parse(cells[0]['code'])
    for node in tree.body:
        if not isinstance(node,ast.FunctionDef):continue
        if node.name=='pl_move':
            code="ev_arm[0] = arm\nev_last[arm] = [result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps]\nev_action[0] = 'move'\nev_terminal[0] = bool(result.terminated or result.truncated)"
        elif node.name=='pl_grip':
            code="ev_arm[0] = arm\nev_action[0] = 'grip'\nev_terminal[0] = bool(response.terminated or response.truncated)\nif ev_last[arm] is not None:\n    ev_last[arm][2] = -1 if close else 1"
        elif node.name=='pl_both':
            code="ev_action[0] = 'both'\nev_terminal[0] = bool(response.first.terminated or response.first.truncated)"
        else:continue
        if not isinstance(node.body[-1],ast.Return):raise ValueError('unexpected frozen wrapper shape')
        node.body[-1:-1]=ast.parse(code).body
    cells[0]['code']=ast.unparse(ast.fix_missing_locations(tree))+'\n'+BOUNDARY_RUNTIME
    for index,cell in enumerate(cells[1:]):
        if any(isinstance(n,ast.Name) and n.id.startswith('ev_') for n in ast.walk(ast.parse(cell['code']))):
            raise ValueError('boundary namespace collision')
        cell['code']+='\nev_snapshot('+str(index)+')'
    # validate_candidate regenerates its content digest; never edit a sealed artifact.
    candidate.pop('candidate_sha256',None)
    candidate=validate_candidate(candidate)
    return {'program':candidate_program(parent,candidate,proposal_ref),'policy_edits':base['policy_edits'],
        'checkpoints':len(cells)-1,'decision_scope':'native source cell boundaries; no Python-stack or physics reset',
        'features':['reached','fraction_cap_used','residual_in_action_units','closed_jaw','cached_holding',
            'cached_age_fraction','remaining_fraction','two_arm_fraction','last_action_was_gripper']}


def online_cell(program,body):
    """Validate a local repair in the existing namespace, without executing it.

    The repair function has local variables and access to the public robot API.
    It cannot redefine compiler-owned bookkeeping or the pending source cells.
    Native action horizon remains the ultimate bound, including failed repairs.
    """
    if not isinstance(body,str) or not body.strip():raise ValueError('empty online repair')
    tree=ast.parse(body)
    local={n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
    allowed={'robo','np','math','print','range','enumerate','zip','len','min','max','abs','int','float','bool','list','tuple','dict','sum','round'}
    if any(isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.id not in local|allowed for n in ast.walk(tree)):
        raise ValueError('online repair reads an undeclared source global')
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal)):
            raise ValueError('online repair must be a local function body without imports/helpers')
        if isinstance(node,ast.Name) and node.id.startswith(('pl_','ev_')):
            raise ValueError('online repair touches runtime-owned state')
        if isinstance(node,ast.Attribute) and (node.attr=='task' or node.attr.startswith('_')):
            raise ValueError('online repair uses identity/private state')
    code=('def ev_model_repair():\n'+textwrap.indent(body,'    ')+
          '\nev_before = pl_clock[0]\nev_model_repair()\nev_after = pl_observe(ev_arm[0])\n'
          'ev_terminal[0] = bool(ev_after.terminated or ev_after.truncated)\n'
          "print('EVOLUTION_INTERVENTION ' + json.dumps({'action':'model', 'steps':pl_clock[0]-ev_before}, sort_keys=True))")
    candidate=copy.deepcopy(program['candidate']);candidate.pop('candidate_sha256',None)
    candidate['cells'].append({'title':'validated-online-repair','code':code})
    validate_candidate(candidate)
    return code
