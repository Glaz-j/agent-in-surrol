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


def sl_f_89b3df58e939e57d_v0(arg0, arg1, arg2):
    local0 = robo.state()
    print(local0)
    print(robo.move_to(list(local0.desired_goal), step_clip=arg0 * local0.world_scale, tol=arg1 * local0.success_radius, max_steps=min(arg2, local0.steps_left)))
    return (local0,)

def sl_call_89b3df58e939e57d(arg0, arg1, arg2):
    version = sl_decide('89b3df58e939e57d74e20e600d6a4ada35a7ad317f661d05313e792b94c6cd51', 0, [0.125, 0.0, 1.0])
    return sl_f_89b3df58e939e57d_v0(arg0, arg1, arg2)

st, = sl_call_89b3df58e939e57d(0.01, 0.2, 40)