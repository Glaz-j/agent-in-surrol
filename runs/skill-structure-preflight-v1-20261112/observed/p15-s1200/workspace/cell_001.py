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


def sl_f_27b00764cc87b425_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = robo.state(arg1).place_point
    print(arg2, local0)
    print(robo.move_to(local0, -arg3, arm=arg4, step_clip=arg5 * arg0, max_steps=arg6))
    print(robo.state(arg7))
    return (local0,)

def sl_call_27b00764cc87b425(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('27b00764cc87b4252aa48189817c21d159c35126b250d870ddf8790b59614b9c', 0, [0.125, 0.0, 1.0])
    return sl_f_27b00764cc87b425_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_7c13b93fdaba3497_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    local0 = robo.state(arg0)
    local1 = robo.state(arg1)
    local2 = arg2 * local0.world_scale
    local3 = np.array(local0.grasp_point)
    local4 = np.array(local1.grasp_point)
    print(arg3)
    print(robo.move_to_both(local3.tolist(), -arg4, (local4 + [arg5, arg6, arg7 * local2]).tolist(), arg8, target_angle0=-math.pi / arg9, target_angle1=-math.pi / arg10, step_clip=arg11 * local2, max_steps=arg12))
    print(robo.state(arg13))
    return (local0, local1, local2, local3, local4)

def sl_call_7c13b93fdaba3497(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    version = sl_decide('7c13b93fdaba3497e4000eb08f5948a87fa3ebc85043cebb89a99347aed2a595', 0, [0.125, 0.0, 1.0])
    return sl_f_7c13b93fdaba3497_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

def sl_f_b9b6bda103b2dc35_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    local0 = np.array(robo.state(arg2).tip_pos) + [-arg3, arg4, arg5]
    print(robo.move_to(local0.tolist(), arg6, arm=arg7, step_clip=arg8, max_steps=arg9))
    print(robo.state(arg10))
    print(robo.state(arg11))
    return (local0,)

def sl_call_b9b6bda103b2dc35(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    version = sl_decide('b9b6bda103b2dc35851ab2789b81e66e15c9af1b25d4e5610db69eb3deb11806', arg0, [0.25, 1.0, 1.0])
    return sl_f_b9b6bda103b2dc35_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

def sl_f_d1fff77be550100a_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    local0 = np.array(robo.state(arg0).grasp_point)
    print(robo.move_to((local0 + [arg1, arg2, arg3]).tolist(), arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.move_to(local0.tolist(), arg8, arm=arg9, step_clip=arg10, max_steps=arg11))
    print(robo.set_gripper(True, arm=arg12, steps=arg13))
    print(robo.state(arg14))
    return (local0,)

def sl_call_d1fff77be550100a(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    version = sl_decide('d1fff77be550100a4e270a62549df0c61b471cacedd9b40022671a265858b4c9', arg5, [0.375, 1.0, 1.0])
    return sl_f_d1fff77be550100a_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

print(robo.state(0))
print(robo.state(1))