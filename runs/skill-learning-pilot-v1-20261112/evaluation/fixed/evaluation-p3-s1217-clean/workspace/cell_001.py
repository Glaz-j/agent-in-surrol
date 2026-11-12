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
        state = robo.state(arm=arm)
        scale = max(0.000001, state.world_scale)
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        grasp_distance = float(np.linalg.norm(np.asarray(state.tip_pos)-np.asarray(state.grasp_point))) if state.grasp_point is not None else 0.0
        height = (state.tip_pos[2]-state.grasp_point[2])/(0.01*scale) if state.grasp_point is not None else 0.0
        features = [float(state.holding), max(0.0,min(1.0,state.steps_left / 50)), min(10.0,max(0.0,goal/(0.01*scale))), min(10.0,grasp_distance/(0.01*scale)), max(-10.0,min(10.0,height)), float(state.grasp_point is not None), robo.n_arms/2.0, structural[0], structural[1], structural[2]]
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


def sl_f_0e89662d3659819e_v0(arg0, arg1, arg2, arg3):
    print(arg0)
    print(robo.move_to(arg0.desired_goal, gripper=arg1, step_clip=arg2, max_steps=arg3))
    return ()

def sl_f_0e89662d3659819e_v1(arg0, arg1, arg2, arg3):
    print(arg0)
    print(robo.move_to(arg0.desired_goal, gripper=arg1, step_clip=arg2, max_steps=arg3))
    return ()

def sl_f_0e89662d3659819e_v2(arg0, arg1, arg2, arg3):
    print(arg0)
    print(robo.move_to(arg0.desired_goal, gripper=arg1, step_clip=arg2, max_steps=arg3))
    return ()

def sl_call_0e89662d3659819e(arg0, arg1, arg2, arg3):
    version = sl_decide('0e89662d3659819e33cb46ee46deaffc4de4a1aea35d9b4cd213a6a210c128d8', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_0e89662d3659819e_v1(arg0, arg1, arg2, arg3)
    if version == 2:
        return sl_f_0e89662d3659819e_v2(arg0, arg1, arg2, arg3)
    return sl_f_0e89662d3659819e_v0(arg0, arg1, arg2, arg3)

s = robo.state()
sl_call_0e89662d3659819e(s, 1.0, 0.05, 15)
print(robo.state())