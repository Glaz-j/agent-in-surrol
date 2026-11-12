"""Generate public-observation skill dispatch inside native Python cells."""
import ast

from .routing import validate_policy

BODY='''
sl_counter = [0]

def sl_decide(skill, arm, structural):
    index = sl_counter[0]
    sl_counter[0] += 1
    features = None
    observed_step = None
    selected = 0
    if sl_policy['kind'] == 'learned' and skill not in sl_policy['models']:
        selected = 0
    else:
        SL_OBSERVATION
        observed_step = state.step
        if sl_policy['kind'] == 'fixed':
            selected = sl_policy['version']
        elif sl_policy['kind'] == 'probe':
            if index == sl_policy['index']:
                selected = sl_policy['version']
        else:
            best = sl_policy['threshold']
            for version in sorted(sl_policy['models'][skill]):
                model = sl_policy['models'][skill][version]
                supported = all([model['lower'][i]-model['margin'] <= features[i] <= model['upper'][i]+model['margin'] for i in range(10)])
                if supported:
                    value = model['coefficients'][0] + sum([model['coefficients'][i+1]*features[i] for i in range(10)])
                    if value > best:
                        selected = int(version)
                        best = value
    print('SKILL_ENTRY ' + json.dumps({'index':index, 'skill':skill, 'features':features, 'version':selected, 'step':observed_step, 'arm':arm}, sort_keys=True))
    return selected
'''


def prelude(policy,ecm,horizon):
    if policy['kind']=='none':return ''
    if ecm:
        observation="""state = robo.state()
        scale = max(0.000001, state.world_scale)
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        features = [0.0, max(0.0,min(1.0,state.steps_left / SL_HORIZON)), min(10.0,max(0.0,goal/(0.01*scale))), 0.0, 0.0, 0.0, 0.0, structural[0], structural[1], structural[2]]"""
    else:
        observation="""state = robo.state(arm=arm)
        scale = max(0.000001, state.world_scale)
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        grasp_distance = float(np.linalg.norm(np.asarray(state.tip_pos)-np.asarray(state.grasp_point))) if state.grasp_point is not None else 0.0
        height = (state.tip_pos[2]-state.grasp_point[2])/(0.01*scale) if state.grasp_point is not None else 0.0
        features = [float(state.holding), max(0.0,min(1.0,state.steps_left / SL_HORIZON)), min(10.0,max(0.0,goal/(0.01*scale))), min(10.0,grasp_distance/(0.01*scale)), max(-10.0,min(10.0,height)), float(state.grasp_point is not None), robo.n_arms/2.0, structural[0], structural[1], structural[2]]"""
    return 'import json\nsl_policy = '+repr(policy)+'\n'+BODY.replace('SL_OBSERVATION',observation).replace('SL_HORIZON',str(horizon))


def arm_expression(spec):
    fn=ast.parse(spec['function']).body[0]
    for node in ast.walk(fn):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name) and node.func.value.id=='robo':
            arm=next((k.value for k in node.keywords if k.arg=='arm'),ast.Constant(0))
            if isinstance(arm,ast.Constant) and type(arm.value) is int and arm.value in (0,1):return ast.unparse(arm)
            if isinstance(arm,ast.Name) and arm.id in spec['arguments']:return arm.id
            return '0'
    return '0'


def wrapper(key,spec,calls,policy):
    header='def sl_call_'+key[:16]+'('+', '.join(spec['arguments'])+'):\n'
    if policy['kind']=='none':return header+'    return '+calls[0]
    f=spec['flags'];structural=[min(1.,f['actuation_count']/8),float(f['grip']),float(f['observe'])]
    body='    version = sl_decide('+repr(key)+', '+arm_expression(spec)+', '+repr(structural)+')\n'
    for index,call in enumerate(calls[1:],1):body+=f'    if version == {index}:\n        return {call}\n'
    return header+body+'    return '+calls[0]
