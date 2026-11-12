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


def sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(robo.move_to(arg0, arg2, arm=arg3, step_clip=arg4, max_steps=arg5))
    print(robo.set_gripper(True, arm=arg6, steps=arg7))
    print(robo.move_to([arg0[arg8], arg0[arg9], arg1], -arg10, arm=arg11, step_clip=arg12, max_steps=arg13))
    print(robo.state(arg14))
    return ()

def sl_call_0cf0c94357f273fc(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    version = sl_decide('0cf0c94357f273fc57ecd6c17ca4ac932c3f28e6c35024d069408ecbe77a61ec', arg3, [0.375, 1.0, 1.0])
    return sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_2743300720328ec6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg1[arg2], -arg3, arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    print(robo.state(arg9))
    return ()

def sl_call_2743300720328ec6(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('2743300720328ec6fdc8c842353c44af569e9dab2570979a7dde0d1ece09283d', arg5, [0.125, 0.0, 1.0])
    return sl_f_2743300720328ec6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_a738ee7374da3f18_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17):
    local0 = np.array(robo.state(arg0).grasp_point)
    print(robo.move_to([local0[arg1], local0[arg2], arg3], arg4, arm=arg5, target_yaw=robo.state(arg6).object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    print(robo.move_to(local0, arg9, arm=arg10, step_clip=arg11, max_steps=arg12))
    print(robo.set_gripper(True, arm=arg13, steps=arg14))
    print(robo.set_gripper(False, arm=arg15, steps=arg16))
    print(robo.state(arg17))
    return (local0,)

def sl_call_a738ee7374da3f18(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17):
    version = sl_decide('a738ee7374da3f18c0c9e7e956ecdca60eee8016c5b20e0f3e05faf09efe0c3a', arg5, [0.5, 1.0, 1.0])
    return sl_f_a738ee7374da3f18_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16, arg17)

def sl_f_d5609c76b096c997_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    local0 = arg2
    local1 = np.array(arg0.grasp_point)
    local2 = local1[arg3] + arg4 * local0
    local3 = local1 + np.array([arg5, arg6, arg7])
    local4 = [arg1.grasp_point[arg8], arg9, arg10]
    print(robo.move_to_both(local4, arg11, local3, arg12, target_angle0=arg1.object_yaw + math.pi, target_angle1=arg0.object_yaw, step_clip=arg13, max_steps=arg14))
    return (local0, local1, local2, local3, local4)

def sl_call_d5609c76b096c997(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    version = sl_decide('d5609c76b096c997f627de213c898d02a56639675d12c5bb482bdb891d7eaa2c', 0, [0.125, 0.0, 0.0])
    return sl_f_d5609c76b096c997_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_d6ee67d98412a27b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    local0 = robo.state(arg0)
    print(robo.move_to([local0.tip_pos[arg1], local0.tip_pos[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    local1 = robo.state(arg8)
    local2 = local1.place_point
    print(robo.move_to([local2[arg9], local2[arg10], local1.tip_pos[arg11]], -arg12, arm=arg13, step_clip=arg14, max_steps=arg15))
    print(robo.state(arg16))
    return (local0, local1, local2)

def sl_call_d6ee67d98412a27b(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16):
    version = sl_decide('d6ee67d98412a27b2f22c59b144163279b5413c2d24fd0bb7a82254448d3b7c7', 0, [0.25, 0.0, 1.0])
    return sl_f_d6ee67d98412a27b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15, arg16)

def sl_f_e195707f802d97c8_v0(arg0, arg1, arg2):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    print(robo.state(arg2))
    return ()

def sl_call_e195707f802d97c8(arg0, arg1, arg2):
    version = sl_decide('e195707f802d97c89070e9104ed3f80f17f9a953d76d88cdc9677ea159c0f347', arg0, [0.125, 1.0, 1.0])
    return sl_f_e195707f802d97c8_v0(arg0, arg1, arg2)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)