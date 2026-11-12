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


def sl_f_07607c6aab5f30da_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = robo.state()
    print(local0)
    local1 = np.array(local0.grasp_point)
    local2 = np.array(local0.place_point)
    local3 = arg0 * local0.world_scale
    print(arg1)
    print(robo.move_to(local1 + [arg2, arg3, arg4 * local3], gripper=arg5, step_clip=arg6 * local3, max_steps=arg7))
    return (local0, local1, local2, local3)

def sl_call_07607c6aab5f30da(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('07607c6aab5f30da4f4f1b0f79bacb3853f69b6761260bda9009a56246ca636c', 0, [0.125, 0.0, 1.0])
    return sl_f_07607c6aab5f30da_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_a9ab734a871f3811_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    print(arg3, robo.move_to([arg0[arg4], arg0[arg5], arg2[arg6] + arg7 * arg1], gripper=-arg8, step_clip=arg9 * arg1, max_steps=arg10))
    return ()

def sl_call_a9ab734a871f3811(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    version = sl_decide('a9ab734a871f3811bed5df7276560265c5912d10692112983e4bf39f25a1697f', 0, [0.125, 0.0, 0.0])
    return sl_f_a9ab734a871f3811_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_b9721a7425a92d7b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(arg2, robo.move_to(arg0, gripper=arg3, step_clip=arg4 * arg1, max_steps=arg5))
    print(arg6, robo.set_gripper(True, steps=arg7))
    print(arg8, robo.move_to(arg0 + [arg9, arg10, arg11 * arg1], gripper=-arg12, max_steps=arg13))
    print(robo.state())
    return ()

def sl_call_b9721a7425a92d7b(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    version = sl_decide('b9721a7425a92d7bf1eed89868099c03e9156923fd14648e00677b90f50257f1', 0, [0.375, 1.0, 1.0])
    return sl_f_b9721a7425a92d7b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

def sl_f_e76cfe65b7b819eb_v0(arg0, arg1, arg2, arg3, arg4, arg5):
    print(arg2, robo.move_to(arg0, gripper=-arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_call_e76cfe65b7b819eb(arg0, arg1, arg2, arg3, arg4, arg5):
    version = sl_decide('e76cfe65b7b819ebaf7fa29bbeac9e21a64c0e9f899c5325f3ef5b59a21941dd', 0, [0.125, 0.0, 0.0])
    return sl_f_e76cfe65b7b819eb_v0(arg0, arg1, arg2, arg3, arg4, arg5)

s, g, goal, u = sl_call_07607c6aab5f30da(0.01, 'Plan: hover ~10, descent ~9, close 4, lift ~9, transport ~8, final ~3; under 50 steps.', 0, 0, 2.5, 1, 0.8, 13)