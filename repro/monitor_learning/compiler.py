"""Compile a generated PSM policy/monitor pair into native Python cells.

Only move_to endpoints are monitored in this first compiler. Existing state
queries are cached without extra queries. The decision sees cached state and
the public Move return before any paid monitor observation.
"""
import ast
import copy
import json
import textwrap

import repro.code_as_action
from repro.program_learning.artifacts import validate_program
from repro.program_learning.analysis import python_cells
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA,validate_candidate
from repro.operator_learning.edits import rewrite_cells,validate_operator

FEATURES=('reached','fraction_cap_used','residual_in_action_units','closed_jaw',
          'cached_holding','cached_age_fraction','remaining_fraction','two_arm_fraction')


def need(condition,message):
    if not condition:raise ValueError(message)


def validate_pair(pair):
    need(type(pair) is dict and set(pair)=={'id','rationale','policy_rules','monitor_expression','repair_body','failure_boundary'},'pair fields')
    import re
    need(type(pair['id']) is str and re.fullmatch('[a-z][a-z0-9_]{0,39}',pair['id']),'pair id')
    need(all(type(pair[k]) is str and pair[k].strip() for k in ('rationale','monitor_expression','repair_body','failure_boundary')),'pair text missing')
    need(type(pair['policy_rules']) is list and len(pair['policy_rules'])<=4,'at most four control rules')
    if pair['policy_rules']:
        validate_operator({'id':pair['id'],'origin':'induction','parents':[],'rationale':pair['rationale'],
            'failure_boundary':pair['failure_boundary'],'rules':pair['policy_rules']})
    monitor=ast.parse(pair['monitor_expression'],mode='eval')
    allowed={'state','previous','result','target','gripper','arm','yaw','pitch','tol','speed','cap','budget','np','math',
             'abs','min','max','float','int','bool','len','list','tuple'}
    for n in ast.walk(monitor):
        if isinstance(n,ast.Name):need(n.id in allowed,'monitor has undeclared input')
        if isinstance(n,ast.Attribute):need(not n.attr.startswith('_') and n.attr!='task','private/identity monitor attribute')
        need(not isinstance(n,(ast.NamedExpr,ast.Lambda,ast.Await,ast.Yield)),'monitor must be an expression')
        if isinstance(n,ast.Call):
            f=n.func
            while isinstance(f,ast.Attribute):f=f.value
            need(isinstance(f,ast.Name) and f.id in {'np','math','abs','min','max','float','int','bool','len','list','tuple'},'monitor call has side effects or unsupported root')
    repair=ast.parse(pair['repair_body'])
    need(repair.body and isinstance(repair.body[-1],ast.Return),'repair must end with an explicit Move return')
    for n in ast.walk(repair):
        if isinstance(n,ast.Name):need(not n.id.startswith('pl_'),'repair accesses compiler-owned state')
        if isinstance(n,ast.Attribute):need(n.attr!='task' and not n.attr.startswith('_'),'repair uses private/identity field')
        need(not isinstance(n,(ast.FunctionDef,ast.ClassDef,ast.Global,ast.Nonlocal,ast.Import,ast.ImportFrom)),'repair cannot define helpers or mutate global control')
        if isinstance(n,ast.Return):need(n.value is not None and not (isinstance(n.value,ast.Constant) and n.value.value is None),'repair must return Move')
    return pair


RUNTIME='''
import json
pl_clock = [0]
pl_cache = [None for i in range(robo.n_arms)]
pl_cache_clock = [0 for i in range(robo.n_arms)]
pl_counter = [0]
pl_repair_count = [0]
pl_mode = MODE_LITERAL
pl_probe = PROBE_LITERAL
pl_coefficients = COEFFICIENTS_LITERAL
pl_threshold = THRESHOLD_LITERAL

def pl_observe(arm=0, step=-1):
    observed = robo.state(arm=arm, step=step)
    if step == -1:
        pl_clock[0] = observed.step
        pl_cache[arm] = observed
        pl_cache_clock[arm] = observed.step
    return observed

def pl_grip(close=True, *, arm=0, steps=4):
    response = robo.set_gripper(close, arm=arm, steps=steps)
    pl_clock[0] += response.steps_used
    return response

def pl_both(xyz0, gripper0, xyz1, gripper1, *, target_angle0=None, target_angle1=None, tol=None, step_clip=None, max_steps=40):
    response = robo.move_to_both(xyz0, gripper0, xyz1, gripper1, target_angle0=target_angle0, target_angle1=target_angle1, tol=tol, step_clip=step_clip, max_steps=max_steps)
    pl_clock[0] += max(response.first.steps_used, response.second.steps_used)
    return response

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(MONITOR_EXPRESSION)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
REPAIR_BODY

def pl_move(xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None, tol=None, step_clip=None, max_steps=40):
    result = robo.move_to(xyz, gripper, arm=arm, target_yaw=target_yaw, target_pitch=target_pitch, tol=tol, step_clip=step_clip, max_steps=max_steps)
    pl_clock[0] += result.steps_used
    index = pl_counter[0]
    pl_counter[0] += 1
    cache_miss = pl_cache[arm] is None
    if cache_miss:
        pl_observe(arm)
    previous = pl_cache[arm]
    checkpoint_step = pl_clock[0]
    age = max(0, pl_clock[0] - pl_cache_clock[arm])
    remaining = max(0, previous.steps_left - age)
    features = [float(result.reached), min(2.0, result.steps_used / max(1, max_steps)), min(10.0, result.final_dist / max(0.000001, 0.01 * robo.world_scale)), float(gripper < 0), float(previous.holding), min(1.0, age / 50.0), min(1.0, remaining / 50.0), robo.n_arms / 2.0]
    score = pl_coefficients[0]
    for i in range(len(features)):
        score += pl_coefficients[i+1] * features[i]
    check = False
    if pl_mode == 'always':
        check = True
    elif pl_mode == 'probe':
        check = index == pl_probe
    elif pl_mode == 'threshold':
        check = not result.reached
    elif pl_mode == 'periodic':
        check = index % 2 == 0
    elif pl_mode == 'learned':
        check = score > pl_threshold
    allowed = not result.terminated and not result.truncated and remaining > 0
    check = bool(check and allowed)
    fired = False
    repaired = False
    repair_steps = 0
    if check:
        state = pl_observe(arm)
        budget = state.steps_left
        fired = pl_monitor(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget)
        if fired and not state.terminated and not state.truncated and budget > 0 and pl_repair_count[0] < 2:
            pl_repair_count[0] += 1
            before_repair_step = state.step
            result = pl_repair(state, previous, result, xyz, gripper, arm, target_yaw, target_pitch, tol, step_clip, max_steps, budget)
            after_repair = pl_observe(arm)
            repair_steps = after_repair.step - before_repair_step
            repaired = True
    event = {'index':index, 'step':checkpoint_step, 'features':features, 'score':float(score), 'check':check, 'allowed':bool(allowed), 'fired':bool(fired), 'repaired':repaired, 'repair_steps':repair_steps, 'cache_miss':cache_miss}
    print('MONITOR_EVENT ' + json.dumps(event, sort_keys=True))
    return result
'''


def compile_pair(parent,pair,mode,proposal_ref,*,probe=-1,coefficients=None,threshold=0.0):
    validate_pair(pair);bundle,_=validate_program(parent)
    need(parent['kind']=='original' and parent['task'] not in ('ECMReach','MisOrient','StaticTrack','ActiveTrack'),'this compiler requires original PSM code')
    need(mode in ('never','probe','always','threshold','periodic','learned'),'unknown allocation mode')
    coefficients=coefficients if coefficients is not None else [0.0]*(len(FEATURES)+1)
    import math
    need(len(coefficients)==len(FEATURES)+1 and all(type(x) in (int,float) and math.isfinite(x) for x in coefficients),'finite allocator coefficients required')
    need(type(probe) is int and type(threshold) in (int,float) and math.isfinite(threshold),'invalid probe/threshold')
    cells=[{'title':f'cell-{i}','code':c['code']} for i,c in enumerate(python_cells(parent['responses']))]
    if pair['policy_rules']:cells,policy_edits=rewrite_cells(cells,{'rules':pair['policy_rules']})
    else:policy_edits=[]
    instrumented=[]
    class Instrument(ast.NodeTransformer):
        def visit_Attribute(self,node):
            if isinstance(node.value,ast.Name) and node.value.id=='robo':
                names={'state':'pl_observe','move_to':'pl_move','set_gripper':'pl_grip','move_to_both':'pl_both'}
                if node.attr in names:return ast.copy_location(ast.Name(id=names[node.attr],ctx=node.ctx),node)
                need(node.attr not in ('home',),'untracked physical API in monitored policy')
            return self.generic_visit(node)
    for cell in cells:
        tree=ast.parse(cell['code'])
        need(not any(isinstance(n,ast.Name) and n.id.startswith('pl_') for n in ast.walk(tree)),'compiler name collision')
        tree=ast.fix_missing_locations(Instrument().visit(tree))
        instrumented.append({'title':cell['title'],'code':ast.unparse(tree)})
    code=RUNTIME.replace('MODE_LITERAL',repr(mode)).replace('PROBE_LITERAL',str(probe)).replace('COEFFICIENTS_LITERAL',repr(coefficients)).replace('THRESHOLD_LITERAL',repr(float(threshold)))
    code=code.replace('MONITOR_EXPRESSION',pair['monitor_expression']).replace('REPAIR_BODY',textwrap.indent(pair['repair_body'],'    '))
    finish=None
    for response in parent['responses']:
        for call in response.get('tool_calls',[]):
            if call['function']['name']=='finish':finish=json.loads(call['function']['arguments'])
    candidate=validate_candidate({'schema':SCHEMA,'task':parent['task'],'source_bundle_sha256':bundle['bundle_sha256'],
        'parent_policy_sha256':parent['source_policy_sha256'],'cells':[{'title':'monitor-runtime','code':code},*instrumented],'finish':finish})
    return {'program':candidate_program(parent,candidate,proposal_ref),'policy_edits':policy_edits,
            'mode':mode,'probe':probe,'coefficients':coefficients,'threshold':threshold,'features':list(FEATURES)}
