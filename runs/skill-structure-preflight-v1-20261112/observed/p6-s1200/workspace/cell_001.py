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


def sl_f_077724897b654cea_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg1[arg3], arg1[arg4], arg1[arg5] + arg6 * arg2], gripper=arg7, target_yaw=arg0, step_clip=arg8 * arg2, max_steps=arg9))
    return ()

def sl_call_077724897b654cea(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('077724897b654cea918ae59304f4fa68ace904c88a137e4a2fb218b630753989', 0, [0.125, 0.0, 0.0])
    return sl_f_077724897b654cea_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_1d8f0267cb0cb204_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    local0 = robo.state().place_point
    print(robo.move_to([local0[arg2], local0[arg3], arg0], gripper=-arg4, step_clip=arg5 * arg1, max_steps=arg6))
    return (local0,)

def sl_call_1d8f0267cb0cb204(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    version = sl_decide('1d8f0267cb0cb20434a5519df24fed6be2fdcb53a09c5f04cd14243125842be9', 0, [0.125, 0.0, 1.0])
    return sl_f_1d8f0267cb0cb204_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6)

def sl_f_9e49751a85f4bfa0_v0(arg0):
    print(robo.set_gripper(False, steps=arg0))
    return ()

def sl_call_9e49751a85f4bfa0(arg0):
    version = sl_decide('9e49751a85f4bfa04067499e627eae63a6c816ab245c00fd90fd449f2b0dedd2', 0, [0.125, 1.0, 0.0])
    return sl_f_9e49751a85f4bfa0_v0(arg0)

def sl_f_ab4efa6d1f4971c1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.move_to(arg1.tolist(), gripper=arg4, target_yaw=arg0, step_clip=arg5 * arg2, max_steps=arg6))
    print(robo.set_gripper(True, steps=arg7))
    print(robo.move_to([arg1[arg8], arg1[arg9], arg3], gripper=-arg10, max_steps=arg11))
    print(robo.state())
    return ()

def sl_call_ab4efa6d1f4971c1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    version = sl_decide('ab4efa6d1f4971c19e7a3d3af41e73cf10e83f2a92b0bf06e430a6185fb31e0b', 0, [0.375, 1.0, 1.0])
    return sl_f_ab4efa6d1f4971c1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('Plan: hover and align ~10 steps; descend ~9; close 4; lift ~9; transport ~6; release 6. high=', high)
sl_call_077724897b654cea(yaw, g, u, 0, 1, 2, 2.5, 1, 0.8, 13)