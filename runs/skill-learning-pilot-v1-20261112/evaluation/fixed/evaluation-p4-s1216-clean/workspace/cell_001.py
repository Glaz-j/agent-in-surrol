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


def sl_f_3810a94c1550fb83_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = np.array(arg0.place_point)
    print(arg3)
    print(robo.move_to([arg1[arg4], arg1[arg5], arg1[arg6] + arg7 * arg2], gripper=arg8, target_yaw=arg0.object_yaw, step_clip=arg9 * arg2, max_steps=arg10))
    return (local0,)

def sl_f_3810a94c1550fb83_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = np.array(arg0.place_point)
    print(arg3)
    print(robo.move_to([arg1[arg4], arg1[arg5], arg1[arg6] + arg7 * arg2], gripper=arg8, target_yaw=arg0.object_yaw, step_clip=arg9 * arg2, max_steps=arg10))
    return (local0,)

def sl_f_3810a94c1550fb83_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = np.array(arg0.place_point)
    print(arg3)
    print(robo.move_to([arg1[arg4], arg1[arg5], arg1[arg6] + arg7 * arg2], gripper=arg8, target_yaw=arg0.object_yaw, step_clip=arg9 * arg2, max_steps=arg10))
    return (local0,)

def sl_call_3810a94c1550fb83(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    version = sl_decide('3810a94c1550fb83eadc0af584854c9a75487754c4960f2811e3bc3bab148333', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_3810a94c1550fb83_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)
    if version == 2:
        return sl_f_3810a94c1550fb83_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)
    return sl_f_3810a94c1550fb83_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_517f32c050719a80_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = arg0[arg2] + arg3 * arg1
    print(arg4, robo.move_to([arg0[arg5], arg0[arg6], local0], gripper=-arg7, max_steps=arg8))
    return (local0,)

def sl_f_517f32c050719a80_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = arg0[arg2] + arg3 * arg1
    print(arg4, robo.move_to([arg0[arg5], arg0[arg6], local0], gripper=-arg7, max_steps=arg8))
    return (local0,)

def sl_f_517f32c050719a80_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = arg0[arg2] + arg3 * arg1
    print(arg4, robo.move_to([arg0[arg5], arg0[arg6], local0], gripper=-arg7, max_steps=arg8))
    return (local0,)

def sl_call_517f32c050719a80(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('517f32c050719a80bbb8f0705c0b126b2735598ca13324cd26fbfb7680ef1d59', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_517f32c050719a80_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_517f32c050719a80_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_517f32c050719a80_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_aa518e01884528d1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, target_yaw=arg1.object_yaw, step_clip=arg5 * arg2, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    return ()

def sl_f_aa518e01884528d1_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, target_yaw=arg1.object_yaw, step_clip=arg5 * arg2, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    return ()

def sl_f_aa518e01884528d1_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, target_yaw=arg1.object_yaw, step_clip=arg5 * arg2, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    return ()

def sl_call_aa518e01884528d1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('aa518e01884528d11a056ddb645602f9fb0f358aeb0100f31dc0fc75ea74adf8', 0, [0.25, 1.0, 0.0])
    if version == 1:
        return sl_f_aa518e01884528d1_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_aa518e01884528d1_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_aa518e01884528d1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    return ()

def sl_f_c5e19a829820817e_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    return ()

def sl_f_c5e19a829820817e_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    return ()

def sl_call_c5e19a829820817e(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('c5e19a829820817ed2e13f6401830313c386ac35a245b39487625036f0383902', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_c5e19a829820817e_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_c5e19a829820817e_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

s = robo.state()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
goal, = sl_call_3810a94c1550fb83(s, g, u, 'Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.', 0, 1, 2, 2.5, 1, 0.8, 12)