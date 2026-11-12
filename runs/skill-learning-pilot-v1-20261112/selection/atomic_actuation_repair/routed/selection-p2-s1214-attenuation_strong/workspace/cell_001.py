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


def sl_f_04cb62b4ec942051_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), -arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    return ()

def sl_f_04cb62b4ec942051_v1(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), -arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    return ()

def sl_f_04cb62b4ec942051_v2(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), -arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    return ()

def sl_call_04cb62b4ec942051(arg0, arg1, arg2, arg3, arg4):
    version = sl_decide('04cb62b4ec942051461cc9d1d1bd3c6029199d244802d49e2782be960a479e7a', arg2, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_04cb62b4ec942051_v1(arg0, arg1, arg2, arg3, arg4)
    if version == 2:
        return sl_f_04cb62b4ec942051_v2(arg0, arg1, arg2, arg3, arg4)
    return sl_f_04cb62b4ec942051_v0(arg0, arg1, arg2, arg3, arg4)

def sl_f_677bfd7f35c6b170_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_677bfd7f35c6b170_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_677bfd7f35c6b170_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_call_677bfd7f35c6b170(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('677bfd7f35c6b1707751678fb26ba832218adbff9edf62d299b5f6ad1d3d240b', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_677bfd7f35c6b170_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_677bfd7f35c6b170_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_677bfd7f35c6b170_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_84da2b6256a3b85a_v0(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg1.tolist(), arg2, arm=arg3, target_yaw=arg0, step_clip=arg4, max_steps=arg5))
    return ()

def sl_f_84da2b6256a3b85a_v1(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg1.tolist(), arg2, arm=arg3, target_yaw=arg0, step_clip=arg4, max_steps=arg5))
    return ()

def sl_f_84da2b6256a3b85a_v2(arg0, arg1, arg2, arg3, arg4, arg5):
    print(robo.move_to(arg1.tolist(), arg2, arm=arg3, target_yaw=arg0, step_clip=arg4, max_steps=arg5))
    return ()

def sl_call_84da2b6256a3b85a(arg0, arg1, arg2, arg3, arg4, arg5):
    version = sl_decide('84da2b6256a3b85ac3c93b80acee22043c424cd5a831e3b0042d7b22f542312f', arg3, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_84da2b6256a3b85a_v1(arg0, arg1, arg2, arg3, arg4, arg5)
    if version == 2:
        return sl_f_84da2b6256a3b85a_v2(arg0, arg1, arg2, arg3, arg4, arg5)
    return sl_f_84da2b6256a3b85a_v0(arg0, arg1, arg2, arg3, arg4, arg5)

def sl_f_b11fb0b767622873_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_b11fb0b767622873_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_b11fb0b767622873_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg0[arg1], arg0[arg2], arg3], arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_call_b11fb0b767622873(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('b11fb0b767622873dd227b74db1fc05c9893ffa01e2327eca86b9818cedb31a2', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_b11fb0b767622873_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_b11fb0b767622873_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_b11fb0b767622873_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_b934eaaa4597b8d6_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    return ()

def sl_f_b934eaaa4597b8d6_v1(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    return ()

def sl_f_b934eaaa4597b8d6_v2(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    return ()

def sl_call_b934eaaa4597b8d6(arg0, arg1, arg2, arg3, arg4):
    version = sl_decide('b934eaaa4597b8d67b79f6fb56c19d5effb5160773e8e91d1794026bad0d4edb', arg2, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_b934eaaa4597b8d6_v1(arg0, arg1, arg2, arg3, arg4)
    if version == 2:
        return sl_f_b934eaaa4597b8d6_v2(arg0, arg1, arg2, arg3, arg4)
    return sl_f_b934eaaa4597b8d6_v0(arg0, arg1, arg2, arg3, arg4)

def sl_f_c3d633f5ec3e4070_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to_both(arg2.tolist(), arg4, arg3.tolist(), arg5, target_angle0=arg0, target_angle1=arg1, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_c3d633f5ec3e4070_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to_both(arg2.tolist(), arg4, arg3.tolist(), arg5, target_angle0=arg0, target_angle1=arg1, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_c3d633f5ec3e4070_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to_both(arg2.tolist(), arg4, arg3.tolist(), arg5, target_angle0=arg0, target_angle1=arg1, step_clip=arg6, max_steps=arg7))
    return ()

def sl_call_c3d633f5ec3e4070(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('c3d633f5ec3e4070262a4e1a4bd0950482584017d8375df57d4754f34a2066fd', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_c3d633f5ec3e4070_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_c3d633f5ec3e4070_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_c3d633f5ec3e4070_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_c7823af42feace3e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg1[arg2], arg1[arg3], arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_c7823af42feace3e_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg1[arg2], arg1[arg3], arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_f_c7823af42feace3e_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg1[arg2], arg1[arg3], arg0], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    return ()

def sl_call_c7823af42feace3e(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('c7823af42feace3eef81f53734c87492a487a70174669421247e495f868da74b', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_c7823af42feace3e_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_c7823af42feace3e_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_c7823af42feace3e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_e273640fe43825e9_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg4], arg5, arm=arg6, target_yaw=arg1.object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    return ()

def sl_f_e273640fe43825e9_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg4], arg5, arm=arg6, target_yaw=arg1.object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    return ()

def sl_f_e273640fe43825e9_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(robo.move_to([arg0[arg2], arg0[arg3], arg4], arg5, arm=arg6, target_yaw=arg1.object_yaw + math.pi, step_clip=arg7, max_steps=arg8))
    return ()

def sl_call_e273640fe43825e9(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('e273640fe43825e908c905b469c69586a4df35bfbb1d4716582a9cb5cc41b8ce', arg6, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_e273640fe43825e9_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_e273640fe43825e9_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_e273640fe43825e9_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_ea5bd3a408ed6e64_v0(arg0, arg1):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    return ()

def sl_f_ea5bd3a408ed6e64_v1(arg0, arg1):
    s = robo.state(arm=arg0)
    if s.terminated or s.truncated or s.steps_left <= 0:
        return ()
    remaining = int(s.steps_left)
    dwell = max(1, min(20, int(arg1)))
    if dwell <= 3:
        print(robo.set_gripper(False, arm=arg0, steps=min(dwell, remaining)))
        return ()
    ready = True
    if s.holding:
        other_holding = False
        if s.n_arms == 2:
            other = robo.state(arm=1 - arg0)
            other_holding = other.holding
        if not other_holding:
            if s.place_point is None:
                ready = False
            else:
                target = np.array(s.tip_pos, dtype=float)
                target[0] = s.place_point[0]
                target[1] = s.place_point[1]
                error = float(np.linalg.norm(target - np.array(s.tip_pos)))
                tolerance = 0.0002 * s.world_scale
                if error > tolerance:
                    ready = False
                    budget = remaining - min(dwell, 4)
                    if budget > 0:
                        result = robo.move_to(target.tolist(), gripper=-1, arm=arg0, step_clip=0.008 * s.world_scale, max_steps=budget)
                        print(result)
                        remaining -= result.steps_used
                        if result.terminated or result.truncated:
                            return ()
                        ready = result.reached
    if ready and remaining > 0:
        print(robo.set_gripper(False, arm=arg0, steps=min(dwell, remaining)))
    else:
        print('Release withheld: placing arm has not reached the placement column.')
    return ()

def sl_f_ea5bd3a408ed6e64_v2(arg0, arg1):
    s = robo.state(arm=arg0)
    if s.terminated or s.truncated or s.steps_left <= 0:
        return ()
    remaining = int(s.steps_left)
    dwell = max(1, min(20, int(arg1)))
    if dwell <= 3:
        print(robo.set_gripper(False, arm=arg0, steps=min(dwell, remaining)))
        return ()
    ready = True
    if s.holding:
        other_holding = False
        if s.n_arms == 2:
            other = robo.state(arm=1 - arg0)
            other_holding = other.holding
        if not other_holding:
            if s.place_point is None:
                ready = False
            else:
                target = np.array(s.tip_pos, dtype=float)
                target[0] = s.place_point[0]
                target[1] = s.place_point[1]
                error = float(np.linalg.norm(target - np.array(s.tip_pos)))
                tolerance = 0.0002 * s.world_scale
                if error > tolerance:
                    ready = False
                    budget = remaining - min(dwell, 4)
                    if budget > 0:
                        result = robo.move_to(target.tolist(), gripper=-1, arm=arg0, step_clip=0.008 * s.world_scale, max_steps=budget)
                        print(result)
                        remaining -= result.steps_used
                        if result.terminated or result.truncated:
                            return ()
                        ready = result.reached
    if ready and remaining > 0:
        print(robo.set_gripper(False, arm=arg0, steps=min(dwell, remaining)))
    else:
        print('Release withheld: placing arm has not reached the placement column.')
    return ()

def sl_call_ea5bd3a408ed6e64(arg0, arg1):
    version = sl_decide('ea5bd3a408ed6e648da688d1b96945757fcd0ef0d5561f757d8521af28dd326f', arg0, [0.125, 1.0, 0.0])
    if version == 1:
        return sl_f_ea5bd3a408ed6e64_v1(arg0, arg1)
    if version == 2:
        return sl_f_ea5bd3a408ed6e64_v2(arg0, arg1)
    return sl_f_ea5bd3a408ed6e64_v0(arg0, arg1)

def sl_f_fab1e4c33fefdf96_v0(arg0, arg1):
    print(robo.set_gripper(True, arm=arg0, steps=arg1))
    return ()

def sl_f_fab1e4c33fefdf96_v1(arg0, arg1):
    print(robo.set_gripper(True, arm=arg0, steps=arg1))
    return ()

def sl_f_fab1e4c33fefdf96_v2(arg0, arg1):
    print(robo.set_gripper(True, arm=arg0, steps=arg1))
    return ()

def sl_call_fab1e4c33fefdf96(arg0, arg1):
    version = sl_decide('fab1e4c33fefdf96ba9e675e18f38a407e571285f52ba732f347d544806d4795', arg0, [0.125, 1.0, 0.0])
    if version == 1:
        return sl_f_fab1e4c33fefdf96_v1(arg0, arg1)
    if version == 2:
        return sl_f_fab1e4c33fefdf96_v2(arg0, arg1)
    return sl_f_fab1e4c33fefdf96_v0(arg0, arg1)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)