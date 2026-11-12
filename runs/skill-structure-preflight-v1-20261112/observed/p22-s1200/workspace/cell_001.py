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


def sl_f_392120a4cf545f11_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    print(robo.state())
    return ()

def sl_call_392120a4cf545f11(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('392120a4cf545f11ef14895ddcee2d6043b31ec1b9b6a01fc4d7e5dce4355bdf', 0, [0.125, 0.0, 1.0])
    return sl_f_392120a4cf545f11_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_66193031c030f511_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    print(arg3, robo.move_to(arg0.tolist(), gripper=arg4, target_yaw=arg1.object_yaw, step_clip=arg5 * arg2, max_steps=arg6))
    print(arg7, robo.set_gripper(True, steps=arg8))
    local0 = arg0[arg9] + arg10 * arg2
    print(arg11, robo.move_to([arg0[arg12], arg0[arg13], local0], gripper=-arg14, max_steps=arg15))
    print(robo.state())
    return (local0,)

def sl_call_66193031c030f511(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    version = sl_decide('66193031c030f5111f56d43fc69c41e2fa7a418680c3c349fcca04bbf8220088', 0, [0.375, 1.0, 1.0])
    return sl_f_66193031c030f511_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15)

def sl_f_db10c23c079bd9a1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = robo.state()
    print(local0)
    local1 = np.array(local0.grasp_point)
    local2 = arg0 * local0.world_scale
    local3 = np.array(local0.place_point)
    print(arg1)
    print(robo.move_to([local1[arg2], local1[arg3], local1[arg4] + arg5 * local2], gripper=arg6, target_yaw=local0.object_yaw, step_clip=arg7 * local2, max_steps=arg8))
    return (local0, local1, local2, local3)

def sl_call_db10c23c079bd9a1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('db10c23c079bd9a1ac6246ba13ad160ee88277a0c11c582b2739c0e442ae002e', 0, [0.125, 0.0, 1.0])
    return sl_f_db10c23c079bd9a1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

s, g, u, goal = sl_call_db10c23c079bd9a1(0.01, 'Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.', 0, 1, 2, 2.5, 1, 0.8, 12)