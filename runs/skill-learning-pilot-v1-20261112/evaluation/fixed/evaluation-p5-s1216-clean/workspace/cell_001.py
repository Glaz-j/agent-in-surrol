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


def sl_f_237fc4f53c1a1b8d_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, step_clip=arg5 * arg1, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    print(arg9, robo.move_to([arg0[arg10], arg0[arg11], arg2], gripper=-arg12, max_steps=arg13))
    return ()

def sl_f_237fc4f53c1a1b8d_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, step_clip=arg5 * arg1, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    print(arg9, robo.move_to([arg0[arg10], arg0[arg11], arg2], gripper=-arg12, max_steps=arg13))
    return ()

def sl_f_237fc4f53c1a1b8d_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, step_clip=arg5 * arg1, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    print(arg9, robo.move_to([arg0[arg10], arg0[arg11], arg2], gripper=-arg12, max_steps=arg13))
    return ()

def sl_call_237fc4f53c1a1b8d(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13):
    version = sl_decide('237fc4f53c1a1b8dd2127898398929b59a21630786fa71d0ded2ecb7e9805957', 0, [0.375, 1.0, 0.0])
    if version == 1:
        return sl_f_237fc4f53c1a1b8d_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)
    if version == 2:
        return sl_f_237fc4f53c1a1b8d_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)
    return sl_f_237fc4f53c1a1b8d_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13)

def sl_f_6d481d077b534977_v0(arg0, arg1, arg2, arg3, arg4, arg5):
    print(arg2, robo.move_to(arg0.tolist(), gripper=-arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_f_6d481d077b534977_v1(arg0, arg1, arg2, arg3, arg4, arg5):
    print(arg2, robo.move_to(arg0.tolist(), gripper=-arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_f_6d481d077b534977_v2(arg0, arg1, arg2, arg3, arg4, arg5):
    print(arg2, robo.move_to(arg0.tolist(), gripper=-arg3, step_clip=arg4 * arg1, max_steps=arg5))
    return ()

def sl_call_6d481d077b534977(arg0, arg1, arg2, arg3, arg4, arg5):
    version = sl_decide('6d481d077b534977667fa80375213eabc7f019ba9a72d357f34ef4c9be4e1301', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_6d481d077b534977_v1(arg0, arg1, arg2, arg3, arg4, arg5)
    if version == 2:
        return sl_f_6d481d077b534977_v2(arg0, arg1, arg2, arg3, arg4, arg5)
    return sl_f_6d481d077b534977_v0(arg0, arg1, arg2, arg3, arg4, arg5)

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

def sl_f_d3e028807c97a482_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg0[arg4] + arg5 * arg1], gripper=arg6, step_clip=arg7 * arg1, max_steps=arg8))
    return ()

def sl_f_d3e028807c97a482_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg0[arg4] + arg5 * arg1], gripper=arg6, step_clip=arg7 * arg1, max_steps=arg8))
    return ()

def sl_f_d3e028807c97a482_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg0[arg4] + arg5 * arg1], gripper=arg6, step_clip=arg7 * arg1, max_steps=arg8))
    return ()

def sl_call_d3e028807c97a482(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('d3e028807c97a4827dc5706a850e75d66e19ac3c922c0789abff3d9465a6f909', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_d3e028807c97a482_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_d3e028807c97a482_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_d3e028807c97a482_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
dest = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover ~9 steps, descend ~9, close 4, lift ~9, transfer ~6, goal ~3; under 50.')
sl_call_d3e028807c97a482(g, u, 0, 1, 2, 2.5, 1, 0.8, 12)