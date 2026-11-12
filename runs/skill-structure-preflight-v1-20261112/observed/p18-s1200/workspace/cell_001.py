import json
sl_policy = {'kind': 'fixed', 'version': 0}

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


def sl_f_6f5baab511d82533_v0(arg0, arg1, arg2, arg3):
    local0 = robo.state()
    local1 = math.degrees(arg0.misorientation_after - arg0.misorientation_before) / (arg0.final_deg - arg0.start_deg)
    local2 = local0.roll_deg - math.degrees(local0.misorientation) / local1
    print(arg1, local1, arg2, local2)
    print(robo.roll_to(local2, max_steps=arg3))
    return (local0, local1, local2)

def sl_call_6f5baab511d82533(arg0, arg1, arg2, arg3):
    version = sl_decide('6f5baab511d82533ef628f9911b868f70ef06f214abb16008cf75dbe49f49bf8', 0, [0.125, 0.0, 1.0])
    return sl_f_6f5baab511d82533_v0(arg0, arg1, arg2, arg3)

def sl_f_a7469e5c6c0ca930_v0(arg0, arg1):
    local0 = robo.state()
    print(local0)
    local1 = robo.roll_by(arg0, max_steps=arg1)
    print(local1)
    return (local0, local1)

def sl_call_a7469e5c6c0ca930(arg0, arg1):
    version = sl_decide('a7469e5c6c0ca930f9236191a56d3dd43a4e0a12018501ba153d296800fcf1f1', 0, [0.125, 0.0, 1.0])
    return sl_f_a7469e5c6c0ca930_v0(arg0, arg1)

before, probe = sl_call_a7469e5c6c0ca930(6.0, 5)