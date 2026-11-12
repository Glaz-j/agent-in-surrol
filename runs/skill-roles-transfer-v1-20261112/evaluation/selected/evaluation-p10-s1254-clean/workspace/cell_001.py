import json
sl_policy = {'kind': 'fixed', 'version': 2}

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
        state = robo.state()
        scale = max(0.000001, state.world_scale)
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        features = [0.0, max(0.0,min(1.0,state.steps_left / 50)), min(10.0,max(0.0,goal/(0.01*scale))), 0.0, 0.0, 0.0, 0.0, structural[0], structural[1], structural[2]]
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


def sl_f_488b0794c9f8ad37_v0(arg0, arg1, arg2):
    return (robo.roll_to(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_f_488b0794c9f8ad37_v1(arg0, arg1, arg2):
    return (robo.roll_to(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_f_488b0794c9f8ad37_v2(arg0, arg1, arg2):
    return (robo.roll_to(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_call_488b0794c9f8ad37(arg0, arg1, arg2):
    version = sl_decide('488b0794c9f8ad37742ae6a17e4a827d1589a15f352ef7b2b3c42df08daf266f', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_488b0794c9f8ad37_v1(arg0, arg1, arg2)
    if version == 2:
        return sl_f_488b0794c9f8ad37_v2(arg0, arg1, arg2)
    return sl_f_488b0794c9f8ad37_v0(arg0, arg1, arg2)

def sl_f_87b9a3d940d4848b_v0(arg0, arg1, arg2):
    return (robo.roll_by(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_f_87b9a3d940d4848b_v1(arg0, arg1, arg2):
    return (robo.roll_by(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_f_87b9a3d940d4848b_v2(arg0, arg1, arg2):
    return (robo.roll_by(deg=arg0, tol_deg=arg1, max_steps=arg2),)

def sl_call_87b9a3d940d4848b(arg0, arg1, arg2):
    version = sl_decide('87b9a3d940d4848bac6546486a713de16c0e685f63a94e72077ebad46a663f33', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_87b9a3d940d4848b_v1(arg0, arg1, arg2)
    if version == 2:
        return sl_f_87b9a3d940d4848b_v2(arg0, arg1, arg2)
    return sl_f_87b9a3d940d4848b_v0(arg0, arg1, arg2)

before = robo.state()
print(before)
probe = sl_call_87b9a3d940d4848b(arg0=6.0, arg2=6, arg1=None)[0]
print(probe)