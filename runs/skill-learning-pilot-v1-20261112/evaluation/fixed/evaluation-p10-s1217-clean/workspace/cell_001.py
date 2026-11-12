import json
sl_policy = {'kind': 'fixed', 'version': 1}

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


def sl_f_87d93aab40e0c8e1_v0(arg0, arg1, arg2):
    print(arg0)
    local0 = robo.roll_by(arg1, max_steps=arg2)
    print(local0)
    return (local0,)

def sl_f_87d93aab40e0c8e1_v1(arg0, arg1, arg2):
    print(arg0)
    local0 = robo.roll_by(arg1, max_steps=arg2)
    print(local0)
    return (local0,)

def sl_f_87d93aab40e0c8e1_v2(arg0, arg1, arg2):
    print(arg0)
    local0 = robo.roll_by(arg1, max_steps=arg2)
    print(local0)
    return (local0,)

def sl_call_87d93aab40e0c8e1(arg0, arg1, arg2):
    version = sl_decide('87d93aab40e0c8e1ce8c6dad6a62cbd2c3aef27827776dc98497d2c53dcdc8c2', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_87d93aab40e0c8e1_v1(arg0, arg1, arg2)
    if version == 2:
        return sl_f_87d93aab40e0c8e1_v2(arg0, arg1, arg2)
    return sl_f_87d93aab40e0c8e1_v0(arg0, arg1, arg2)

def sl_f_a278defd8de1efd0_v0(arg0, arg1):
    print(robo.roll_to(arg0, max_steps=arg1))
    return ()

def sl_f_a278defd8de1efd0_v1(arg0, arg1):
    print(robo.roll_to(arg0, max_steps=arg1))
    return ()

def sl_f_a278defd8de1efd0_v2(arg0, arg1):
    print(robo.roll_to(arg0, max_steps=arg1))
    return ()

def sl_call_a278defd8de1efd0(arg0, arg1):
    version = sl_decide('a278defd8de1efd000e9caa0a28b6a7c5596d3723482f5112d6d262fa384e241', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_a278defd8de1efd0_v1(arg0, arg1)
    if version == 2:
        return sl_f_a278defd8de1efd0_v2(arg0, arg1)
    return sl_f_a278defd8de1efd0_v0(arg0, arg1)

before = robo.state()
probe, = sl_call_87d93aab40e0c8e1(before, 6.0, 6)