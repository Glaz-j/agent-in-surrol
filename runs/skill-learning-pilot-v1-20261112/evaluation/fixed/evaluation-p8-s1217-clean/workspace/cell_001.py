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


def sl_f_35d5f5ec75249d7a_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0.tip_pos[arg1], arg0.tip_pos[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_35d5f5ec75249d7a_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0.tip_pos[arg1], arg0.tip_pos[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_35d5f5ec75249d7a_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0.tip_pos[arg1], arg0.tip_pos[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_call_35d5f5ec75249d7a(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('35d5f5ec75249d7a10e23e925f2068de0f4f018ad3ffd859137261772900c83a', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_35d5f5ec75249d7a_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_35d5f5ec75249d7a_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_35d5f5ec75249d7a_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_73817344e1285f72_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], arg4, arm=arg5, target_yaw=robo.state(arg6).object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    return ()

def sl_f_73817344e1285f72_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], arg4, arm=arg5, target_yaw=robo.state(arg6).object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    return ()

def sl_f_73817344e1285f72_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], arg4, arm=arg5, target_yaw=robo.state(arg6).object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    return ()

def sl_call_73817344e1285f72(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('73817344e1285f7233694cdda9d12c441cd6e8d41cd6560602fb32f6d745cdef', arg5, [0.125, 0.0, 1.0])
    if version == 1:
        return sl_f_73817344e1285f72_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_73817344e1285f72_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_73817344e1285f72_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_7f32145689afd985_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    print(robo.move_to(arg0, arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    print(robo.set_gripper(True, arm=arg5, steps=arg6))
    return ()

def sl_f_7f32145689afd985_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    print(robo.move_to(arg0, arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    print(robo.set_gripper(True, arm=arg5, steps=arg6))
    return ()

def sl_f_7f32145689afd985_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    print(robo.move_to(arg0, arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    print(robo.set_gripper(True, arm=arg5, steps=arg6))
    return ()

def sl_call_7f32145689afd985(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    version = sl_decide('7f32145689afd985365b5570b7fbb92574bf696de8728b65e1ab64c873415dad', arg2, [0.25, 1.0, 0.0])
    if version == 1:
        return sl_f_7f32145689afd985_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6)
    if version == 2:
        return sl_f_7f32145689afd985_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6)
    return sl_f_7f32145689afd985_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6)

def sl_f_89018a86d6078165_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(robo.move_to(arg0, arg2, arm=arg3, step_clip=arg4, max_steps=arg5))
    print(robo.set_gripper(True, arm=arg6, steps=arg7))
    print(robo.move_to([arg0[arg8], arg0[arg9], arg1], -arg10, arm=arg11, step_clip=arg12, max_steps=arg13))
    return ()

def sl_f_89018a86d6078165_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(robo.move_to(arg0, arg2, arm=arg3, step_clip=arg4, max_steps=arg5))
    print(robo.set_gripper(True, arm=arg6, steps=arg7))
    print(robo.move_to([arg0[arg8], arg0[arg9], arg1], -arg10, arm=arg11, step_clip=arg12, max_steps=arg13))
    return ()

def sl_f_89018a86d6078165_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(robo.move_to(arg0, arg2, arm=arg3, step_clip=arg4, max_steps=arg5))
    print(robo.set_gripper(True, arm=arg6, steps=arg7))
    print(robo.move_to([arg0[arg8], arg0[arg9], arg1], -arg10, arm=arg11, step_clip=arg12, max_steps=arg13))
    return ()

def sl_call_89018a86d6078165(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    version = sl_decide('89018a86d607816510ad95f222c4623958be5bcf43a0191b66a1b1881c674a7d', arg3, [0.375, 1.0, 0.0])
    if version == 1:
        return sl_f_89018a86d6078165_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)
    if version == 2:
        return sl_f_89018a86d6078165_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)
    return sl_f_89018a86d6078165_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

def sl_f_9196e2448d935753_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = arg0.place_point
    print(robo.move_to([local0[arg1], local0[arg2], arg0.tip_pos[arg3]], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return (local0,)

def sl_f_9196e2448d935753_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = arg0.place_point
    print(robo.move_to([local0[arg1], local0[arg2], arg0.tip_pos[arg3]], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return (local0,)

def sl_f_9196e2448d935753_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = arg0.place_point
    print(robo.move_to([local0[arg1], local0[arg2], arg0.tip_pos[arg3]], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return (local0,)

def sl_call_9196e2448d935753(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('9196e2448d935753bdec38f4f75630f3ba6c9608bf33163b7dbdee7e9b1782d6', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_9196e2448d935753_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_9196e2448d935753_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_9196e2448d935753_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_d4b1b9831292431b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    local0 = arg0 + np.array([arg3, arg4, arg5])
    local1 = [arg1.grasp_point[arg6], arg7, arg8]
    print(robo.move_to_both(local1, arg9, local0, arg10, target_angle0=arg1.object_yaw + math.pi, target_angle1=arg2.object_yaw, step_clip=arg11, max_steps=arg12))
    return (local0, local1)

def sl_f_d4b1b9831292431b_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    local0 = arg0 + np.array([arg3, arg4, arg5])
    local1 = [arg1.grasp_point[arg6], arg7, arg8]
    print(robo.move_to_both(local1, arg9, local0, arg10, target_angle0=arg1.object_yaw + math.pi, target_angle1=arg2.object_yaw, step_clip=arg11, max_steps=arg12))
    return (local0, local1)

def sl_f_d4b1b9831292431b_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    local0 = arg0 + np.array([arg3, arg4, arg5])
    local1 = [arg1.grasp_point[arg6], arg7, arg8]
    print(robo.move_to_both(local1, arg9, local0, arg10, target_angle0=arg1.object_yaw + math.pi, target_angle1=arg2.object_yaw, step_clip=arg11, max_steps=arg12))
    return (local0, local1)

def sl_call_d4b1b9831292431b(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    version = sl_decide('d4b1b9831292431b6f7e630e90e52bd248ec13537b3fcfb88b5597d432afc820', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_d4b1b9831292431b_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)
    if version == 2:
        return sl_f_d4b1b9831292431b_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)
    return sl_f_d4b1b9831292431b_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)

def sl_f_ea5bd3a408ed6e64_v0(arg0, arg1):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    return ()

def sl_f_ea5bd3a408ed6e64_v1(arg0, arg1):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    return ()

def sl_f_ea5bd3a408ed6e64_v2(arg0, arg1):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    return ()

def sl_call_ea5bd3a408ed6e64(arg0, arg1):
    version = sl_decide('ea5bd3a408ed6e648da688d1b96945757fcd0ef0d5561f757d8521af28dd326f', arg0, [0.125, 1.0, 0.0])
    if version == 1:
        return sl_f_ea5bd3a408ed6e64_v1(arg0, arg1)
    if version == 2:
        return sl_f_ea5bd3a408ed6e64_v2(arg0, arg1)
    return sl_f_ea5bd3a408ed6e64_v0(arg0, arg1)

def sl_f_ecacff22517ae38f_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg1[arg2], -arg3, arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_ecacff22517ae38f_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg1[arg2], -arg3, arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_ecacff22517ae38f_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg1[arg2], -arg3, arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_call_ecacff22517ae38f(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('ecacff22517ae38f613cae7d85fb01447e6edb18664365500bf79969ffb4ae84', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_ecacff22517ae38f_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_ecacff22517ae38f_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_ecacff22517ae38f_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)