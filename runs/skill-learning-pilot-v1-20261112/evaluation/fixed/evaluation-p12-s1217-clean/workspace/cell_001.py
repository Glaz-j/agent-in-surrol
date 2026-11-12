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
        features = [0.0, max(0.0,min(1.0,state.steps_left / 500)), min(10.0,max(0.0,goal/(0.01*scale))), 0.0, 0.0, 0.0, 0.0, structural[0], structural[1], structural[2]]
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


def sl_f_8e32056a95732d9f_v0(arg0):
    print(arg0)
    local0 = robo.track(steps=arg0.steps_left)
    print(local0)
    return (local0,)

def sl_f_8e32056a95732d9f_v1(arg0):
    print(arg0)
    local0 = robo.track(steps=arg0.steps_left)
    print(local0)
    return (local0,)

def sl_f_8e32056a95732d9f_v2(arg0):
    print(arg0)
    local0 = robo.track(steps=arg0.steps_left)
    print(local0)
    return (local0,)

def sl_call_8e32056a95732d9f(arg0):
    version = sl_decide('8e32056a95732d9f83f2a15753c4c4ed173890bc5586c1e5ef2c2b53ea45c893', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_8e32056a95732d9f_v1(arg0)
    if version == 2:
        return sl_f_8e32056a95732d9f_v2(arg0)
    return sl_f_8e32056a95732d9f_v0(arg0)

st = robo.state()
result, = sl_call_8e32056a95732d9f(st)
print(robo.state())