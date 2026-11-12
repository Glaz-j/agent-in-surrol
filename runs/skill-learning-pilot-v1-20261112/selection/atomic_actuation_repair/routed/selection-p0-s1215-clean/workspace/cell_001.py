import json
sl_policy = {'kind': 'learned', 'models': {'9e49751a85f4bfa04067499e627eae63a6c816ab245c00fd90fd449f2b0dedd2': {'1': {'coefficients': [-0.009999863684228465, -9.999863685903745e-09, -1.7820049606804948e-09, -3.173523711570031e-08, -6.150318784211976e-10, -3.709510236512545e-10, -9.999863685903742e-09, -4.999931842951872e-09, -1.2499829607379675e-09, -9.999863685903742e-09, 0.0], 'lower': [1.0, 0.14, 3.1622, 0.022244999438073884, 0.018599999999997507, 1.0, 0.5, 0.125, 1.0, 0.0], 'upper': [1.0, 0.24, 3.1968, 0.08939731539593752, 0.056200000000004025, 1.0, 0.5, 0.125, 1.0, 0.0], 'margin': 0.15, 'scene_clusters': 4, 'samples': 4}, '2': {'coefficients': [-0.009999863684228465, -9.999863685903745e-09, -1.7820049606804948e-09, -3.173523711570031e-08, -6.150318784211976e-10, -3.709510236512545e-10, -9.999863685903742e-09, -4.999931842951872e-09, -1.2499829607379675e-09, -9.999863685903742e-09, 0.0], 'lower': [1.0, 0.14, 3.1622, 0.022244999438073884, 0.018599999999997507, 1.0, 0.5, 0.125, 1.0, 0.0], 'upper': [1.0, 0.24, 3.1968, 0.08939731539593752, 0.056200000000004025, 1.0, 0.5, 0.125, 1.0, 0.0], 'margin': 0.15, 'scene_clusters': 4, 'samples': 4}}, 'b9ca05e1248c4f3d6f54a5e5cd86b173d4a8fa02c6ff8da5c9fd68ea5a67f3b9': {'1': {'coefficients': [0.9869957401100914, 9.869957400865069e-07, 0.00013638154342500663, -0.0014261376381649496, -1.2620629887885477e-05, 8.048559591970959e-05, 9.869957400861484e-07, 4.934978700430742e-07, 1.233744675662797e-07, 0.0, 0.0], 'lower': [1.0, 0.32, 3.0314, 0.02191802910848088, 0.00420000000000087, 1.0, 0.5, 0.125, 0.0, 0.0], 'upper': [1.0, 0.4, 3.3457999999999997, 0.025663982543630275, 0.022799999999998377, 1.0, 0.5, 0.125, 0.0, 0.0], 'margin': 0.15, 'scene_clusters': 4, 'samples': 4}, '2': {'coefficients': [0.9869957401100914, 9.869957400865069e-07, 0.00013638154342500663, -0.0014261376381649496, -1.2620629887885477e-05, 8.048559591970959e-05, 9.869957400861484e-07, 4.934978700430742e-07, 1.233744675662797e-07, 0.0, 0.0], 'lower': [1.0, 0.32, 3.0314, 0.02191802910848088, 0.00420000000000087, 1.0, 0.5, 0.125, 0.0, 0.0], 'upper': [1.0, 0.4, 3.3457999999999997, 0.025663982543630275, 0.022799999999998377, 1.0, 0.5, 0.125, 0.0, 0.0], 'margin': 0.15, 'scene_clusters': 4, 'samples': 4}}, 'de9aa01c9c66a5f3bb0a8cdaba74cfba55e6ba5644773f18228ffa4bee5c4cd0': {'2': {'coefficients': [-0.00999983079603367, -9.999830797708975e-09, -3.817315020422413e-09, -2.2816759804328078e-08, 1.0221098382881202e-09, 2.453190417628311e-10, -9.999830797708984e-09, -4.99991539885449e-09, -1.2499788497136225e-09, 0.0, 0.0], 'lower': [1.0, 0.3, 5.580399999999999, 0.01568311193609511, 0.006400000000006401, 1.0, 0.5, 0.125, 0.0, 0.0], 'upper': [1.0, 0.36, 6.929999999999999, 0.08346616080783971, 0.042799999999996174, 1.0, 0.5, 0.125, 0.0, 0.0], 'margin': 0.15, 'scene_clusters': 4, 'samples': 4}}, 'ea5bd3a408ed6e648da688d1b96945757fcd0ef0d5561f757d8521af28dd326f': {'1': {'coefficients': [-0.015562386905112956, -0.00040604966530242596, 0.0005948417860123363, 0.0003126343547418685, 7.689913862524153e-05, 0.0011161348788430094, -1.5562386908817524e-08, -1.5562386908817527e-08, -1.94529836273483e-09, -1.5562386900360747e-08, 0.0], 'lower': [0.0, 0.18, 2.3409999999999997, 0.02365248401331104, 0.013999999999994017, 1.0, 1.0, 0.125, 1.0, 0.0], 'upper': [1.0, 0.48, 6.1116, 6.822279657123416, 3.288000000000002, 1.0, 1.0, 0.125, 1.0, 0.0], 'margin': 0.15, 'scene_clusters': 4, 'samples': 8}, '2': {'coefficients': [-0.015562386905112956, -0.00040604966530242596, 0.0005948417860123363, 0.0003126343547418685, 7.689913862524153e-05, 0.0011161348788430094, -1.5562386908817524e-08, -1.5562386908817527e-08, -1.94529836273483e-09, -1.5562386900360747e-08, 0.0], 'lower': [0.0, 0.18, 2.3409999999999997, 0.02365248401331104, 0.013999999999994017, 1.0, 1.0, 0.125, 1.0, 0.0], 'upper': [1.0, 0.48, 6.1116, 6.822279657123416, 3.288000000000002, 1.0, 1.0, 0.125, 1.0, 0.0], 'margin': 0.15, 'scene_clusters': 4, 'samples': 8}}}, 'threshold': 0.0}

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


def sl_f_0c99f5e14485d678_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg0[arg3], arg0[arg4], arg0[arg5] + arg6 * arg2], gripper=arg7, target_yaw=arg1.object_yaw, step_clip=arg8 * arg2, max_steps=arg9))
    return ()

def sl_f_0c99f5e14485d678_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg0[arg3], arg0[arg4], arg0[arg5] + arg6 * arg2], gripper=arg7, target_yaw=arg1.object_yaw, step_clip=arg8 * arg2, max_steps=arg9))
    return ()

def sl_f_0c99f5e14485d678_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg0[arg3], arg0[arg4], arg0[arg5] + arg6 * arg2], gripper=arg7, target_yaw=arg1.object_yaw, step_clip=arg8 * arg2, max_steps=arg9))
    return ()

def sl_call_0c99f5e14485d678(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('0c99f5e14485d67858fe2ece2b00bb79e3eaa5177829776ae9da92f9aa83953b', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_0c99f5e14485d678_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)
    if version == 2:
        return sl_f_0c99f5e14485d678_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)
    return sl_f_0c99f5e14485d678_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_7f8486c5860e60a1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg0[arg4] + arg5 * arg1], gripper=-arg6, max_steps=arg7))
    return ()

def sl_f_7f8486c5860e60a1_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg0[arg4] + arg5 * arg1], gripper=-arg6, max_steps=arg7))
    return ()

def sl_f_7f8486c5860e60a1_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg0[arg4] + arg5 * arg1], gripper=-arg6, max_steps=arg7))
    return ()

def sl_call_7f8486c5860e60a1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('7f8486c5860e60a10e2f14f075ff68b27c3a980db380204e767a2af056535d67', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_7f8486c5860e60a1_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_7f8486c5860e60a1_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_7f8486c5860e60a1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_b9ca05e1248c4f3d_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), gripper=-arg2, step_clip=arg3 * arg1, max_steps=arg4))
    return ()

def sl_f_b9ca05e1248c4f3d_v1(arg0, arg1, arg2, arg3, arg4):
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left <= 0:
        return ()
    target = np.array(arg0, dtype=float)
    clip = min(arg3 * arg1, 0.01 * s.world_scale)
    distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
    budget = int(arg4)
    if s.holding and -arg2 < 0 and (clip > 0):
        budget = max(budget, int(math.ceil(distance / clip)) + 2)
    budget = min(budget, int(s.steps_left))
    if budget > 0:
        result = robo.move_to(target.tolist(), gripper=-arg2, step_clip=clip, max_steps=budget)
        print(result)
        if not result.reached and (not result.terminated) and (not result.truncated):
            print('Transport remains incomplete; no completion claim.')
    return ()

def sl_f_b9ca05e1248c4f3d_v2(arg0, arg1, arg2, arg3, arg4):
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left <= 0:
        return ()
    target = np.array(arg0, dtype=float)
    clip = min(arg3 * arg1, 0.01 * s.world_scale)
    distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
    budget = int(arg4)
    if s.holding and -arg2 < 0 and (clip > 0):
        budget = max(budget, int(math.ceil(distance / clip)) + 2)
    budget = min(budget, int(s.steps_left))
    if budget > 0:
        result = robo.move_to(target.tolist(), gripper=-arg2, step_clip=clip, max_steps=budget)
        print(result)
        if not result.reached and (not result.terminated) and (not result.truncated):
            print('Transport remains incomplete; no completion claim.')
    return ()

def sl_call_b9ca05e1248c4f3d(arg0, arg1, arg2, arg3, arg4):
    version = sl_decide('b9ca05e1248c4f3d6f54a5e5cd86b173d4a8fa02c6ff8da5c9fd68ea5a67f3b9', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_b9ca05e1248c4f3d_v1(arg0, arg1, arg2, arg3, arg4)
    if version == 2:
        return sl_f_b9ca05e1248c4f3d_v2(arg0, arg1, arg2, arg3, arg4)
    return sl_f_b9ca05e1248c4f3d_v0(arg0, arg1, arg2, arg3, arg4)

def sl_f_d00e803e1e1d72c9_v0(arg0):
    print(robo.set_gripper(True, steps=arg0))
    return ()

def sl_f_d00e803e1e1d72c9_v1(arg0):
    print(robo.set_gripper(True, steps=arg0))
    return ()

def sl_f_d00e803e1e1d72c9_v2(arg0):
    print(robo.set_gripper(True, steps=arg0))
    return ()

def sl_call_d00e803e1e1d72c9(arg0):
    version = sl_decide('d00e803e1e1d72c9a541bfdc7003b6d79dc2786f27aa32981791f0e094a2c990', 0, [0.125, 1.0, 0.0])
    if version == 1:
        return sl_f_d00e803e1e1d72c9_v1(arg0)
    if version == 2:
        return sl_f_d00e803e1e1d72c9_v2(arg0)
    return sl_f_d00e803e1e1d72c9_v0(arg0)

def sl_f_f6a9741a191a92d8_v0(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    return ()

def sl_f_f6a9741a191a92d8_v1(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    return ()

def sl_f_f6a9741a191a92d8_v2(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    return ()

def sl_call_f6a9741a191a92d8(arg0, arg1, arg2, arg3, arg4, arg5):
    version = sl_decide('f6a9741a191a92d8e9fcd9899434f5e143c2fa7406a3957ac421b235c929f23b', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_f6a9741a191a92d8_v1(arg0, arg1, arg2, arg3, arg4, arg5)
    if version == 2:
        return sl_f_f6a9741a191a92d8_v2(arg0, arg1, arg2, arg3, arg4, arg5)
    return sl_f_f6a9741a191a92d8_v0(arg0, arg1, arg2, arg3, arg4, arg5)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
print('Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, goal ~3; total ~33.')
sl_call_0c99f5e14485d678(g, s, u, 0, 1, 2, 2.5, 1, 0.8, 12)