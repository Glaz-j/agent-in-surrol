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


def sl_f_14243a42e9b5433c_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    local0 = robo.state(arg1).place_point
    print(robo.move_to(list(local0), -arg2, arm=arg3, step_clip=arg4 * arg0, max_steps=arg5))
    print(robo.state(arg6))
    return (local0,)

def sl_call_14243a42e9b5433c(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    version = sl_decide('14243a42e9b5433cf65978f58c0807a098a40eddcdc6b8509b24aba94378289e', 0, [0.125, 0.0, 1.0])
    return sl_f_14243a42e9b5433c_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6)

def sl_f_20492d00eb833fa3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    local0 = np.array(robo.state(arg1).grasp_point)
    local1 = local0.copy()
    local1[arg2] += arg3 * arg0
    print(robo.move_to(local1.tolist(), arg4, arm=arg5, target_pitch=-math.pi / arg6, step_clip=arg7 * arg0, max_steps=arg8))
    print(robo.move_to(local0.tolist(), arg9, arm=arg10, target_pitch=-math.pi / arg11, step_clip=arg12 * arg0, max_steps=arg13))
    print(robo.set_gripper(True, arm=arg14, steps=arg15))
    print(robo.state(arg16))
    return (local0, local1)

def sl_call_20492d00eb833fa3(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    version = sl_decide('20492d00eb833fa31c8cf884358b30e1acbbdd061c0337da663b628963057c08', arg5, [0.375, 1.0, 1.0])
    return sl_f_20492d00eb833fa3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16)

def sl_f_6ab587c45b3ad905_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.set_gripper(False, arm=arg1, steps=arg2))
    local0 = np.array(robo.state(arg3).tip_pos)
    local0[arg4] -= arg5
    print(robo.move_to(local0.tolist(), arg6, arm=arg7, step_clip=arg8 * arg0, max_steps=arg9))
    print(robo.state(arg10))
    print(robo.state(arg11))
    return (local0,)

def sl_call_6ab587c45b3ad905(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    version = sl_decide('6ab587c45b3ad905edf9615aa29ef94f406b5b5af61c18207e6a0adeaa8391fa', arg1, [0.25, 1.0, 1.0])
    return sl_f_6ab587c45b3ad905_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

def sl_f_f210c3473024bbd3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    local0 = arg2 * arg0.world_scale
    local1 = np.array(arg0.grasp_point)
    local2 = np.array(arg1.grasp_point)
    local2[arg3] += arg4 * local0
    print(robo.move_to_both(local1.tolist(), -arg5, local2.tolist(), arg6, target_angle0=-math.pi / arg7, target_angle1=-math.pi / arg8, step_clip=arg9 * local0, max_steps=arg10))
    print(robo.state(arg11))
    print(robo.state(arg12))
    return (local0, local1, local2)

def sl_call_f210c3473024bbd3(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    version = sl_decide('f210c3473024bbd39659ccc5cfbde4aa4720db17265cee8b535b77b88cd87a7e', 0, [0.125, 0.0, 1.0])
    return sl_f_f210c3473024bbd3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)