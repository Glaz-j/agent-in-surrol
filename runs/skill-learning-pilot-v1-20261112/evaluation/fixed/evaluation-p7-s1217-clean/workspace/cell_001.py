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


def sl_f_10fad84b045010dd_v0(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg0, -arg2, arm=arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_f_10fad84b045010dd_v1(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg0, -arg2, arm=arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_f_10fad84b045010dd_v2(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg0, -arg2, arm=arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_call_10fad84b045010dd(arg0, arg1, arg2, arg3, arg4, arg5):
    version = sl_decide('10fad84b045010dd2e649113aeb1c03f66649a65ee2a8cc38e85b08f16d6ba11', arg3, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_10fad84b045010dd_v1(arg0, arg1, arg2, arg3, arg4, arg5)
    if version == 2:
        return sl_f_10fad84b045010dd_v2(arg0, arg1, arg2, arg3, arg4, arg5)
    return sl_f_10fad84b045010dd_v0(arg0, arg1, arg2, arg3, arg4, arg5)

def sl_f_1788a0d34ef5ee16_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    arg0[arg2] -= arg3
    print(robo.move_to(arg0.tolist(), arg4, arm=arg5, step_clip=arg6 * arg1, max_steps=arg7))
    return ()

def sl_f_1788a0d34ef5ee16_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    arg0[arg2] -= arg3
    print(robo.move_to(arg0.tolist(), arg4, arm=arg5, step_clip=arg6 * arg1, max_steps=arg7))
    return ()

def sl_f_1788a0d34ef5ee16_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    arg0[arg2] -= arg3
    print(robo.move_to(arg0.tolist(), arg4, arm=arg5, step_clip=arg6 * arg1, max_steps=arg7))
    return ()

def sl_call_1788a0d34ef5ee16(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('1788a0d34ef5ee1689a66a66ed1588fcb4accfb126717a16e2007a1bf470e17b', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_1788a0d34ef5ee16_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_1788a0d34ef5ee16_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_1788a0d34ef5ee16_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_8c496e452997bf72_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    arg0[arg3] += arg4 * arg1
    print(arg5, arg2, arg0)
    print(robo.move_to_both(arg2.tolist(), -arg6, arg0.tolist(), arg7, target_angle0=-math.pi / arg8, target_angle1=-math.pi / arg9, step_clip=arg10 * arg1, max_steps=arg11))
    return ()

def sl_f_8c496e452997bf72_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    arg0[arg3] += arg4 * arg1
    print(arg5, arg2, arg0)
    print(robo.move_to_both(arg2.tolist(), -arg6, arg0.tolist(), arg7, target_angle0=-math.pi / arg8, target_angle1=-math.pi / arg9, step_clip=arg10 * arg1, max_steps=arg11))
    return ()

def sl_f_8c496e452997bf72_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    arg0[arg3] += arg4 * arg1
    print(arg5, arg2, arg0)
    print(robo.move_to_both(arg2.tolist(), -arg6, arg0.tolist(), arg7, target_angle0=-math.pi / arg8, target_angle1=-math.pi / arg9, step_clip=arg10 * arg1, max_steps=arg11))
    return ()

def sl_call_8c496e452997bf72(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    version = sl_decide('8c496e452997bf72377fd60845c9e991d40a7c2db93db032c38b8350d15e3ae5', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_8c496e452997bf72_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)
    if version == 2:
        return sl_f_8c496e452997bf72_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)
    return sl_f_8c496e452997bf72_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

def sl_f_a9bf1412c93efbe5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = arg0.copy()
    local0[arg2] += arg3 * arg1
    print(robo.move_to(local0.tolist(), arg4, arm=arg5, target_pitch=-math.pi / arg6, step_clip=arg7 * arg1, max_steps=arg8))
    return (local0,)

def sl_f_a9bf1412c93efbe5_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = arg0.copy()
    local0[arg2] += arg3 * arg1
    print(robo.move_to(local0.tolist(), arg4, arm=arg5, target_pitch=-math.pi / arg6, step_clip=arg7 * arg1, max_steps=arg8))
    return (local0,)

def sl_f_a9bf1412c93efbe5_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = arg0.copy()
    local0[arg2] += arg3 * arg1
    print(robo.move_to(local0.tolist(), arg4, arm=arg5, target_pitch=-math.pi / arg6, step_clip=arg7 * arg1, max_steps=arg8))
    return (local0,)

def sl_call_a9bf1412c93efbe5(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('a9bf1412c93efbe5a7b8c26f184a570907391ae6704ecb469e6f4dc4d933e8f6', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_a9bf1412c93efbe5_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_a9bf1412c93efbe5_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_a9bf1412c93efbe5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_e3e0910731660c2d_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to(arg0.tolist(), arg2, arm=arg3, target_pitch=-math.pi / arg4, step_clip=arg5 * arg1, max_steps=arg6))
    print(robo.set_gripper(True, arm=arg7, steps=arg8))
    return ()

def sl_f_e3e0910731660c2d_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to(arg0.tolist(), arg2, arm=arg3, target_pitch=-math.pi / arg4, step_clip=arg5 * arg1, max_steps=arg6))
    print(robo.set_gripper(True, arm=arg7, steps=arg8))
    return ()

def sl_f_e3e0910731660c2d_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to(arg0.tolist(), arg2, arm=arg3, target_pitch=-math.pi / arg4, step_clip=arg5 * arg1, max_steps=arg6))
    print(robo.set_gripper(True, arm=arg7, steps=arg8))
    return ()

def sl_call_e3e0910731660c2d(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('e3e0910731660c2d6ead47ff177ec0558e87bc92d8e5cf3d019e0d6092ba0b96', arg3, [0.25, 1.0, 0.0])
    if version == 1:
        return sl_f_e3e0910731660c2d_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_e3e0910731660c2d_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_e3e0910731660c2d_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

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

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)