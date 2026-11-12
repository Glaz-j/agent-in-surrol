sl_intervention_schedule = {7: {'skill': '677bfd7f35c6b1707751678fb26ba832218adbff9edf62d299b5f6ad1d3d240b', 'version': 2}}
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
        scale = max(1e-06, state.world_scale)
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        grasp_distance = float(np.linalg.norm(np.asarray(state.tip_pos) - np.asarray(state.grasp_point))) if state.grasp_point is not None else 0.0
        height = (state.tip_pos[2] - state.grasp_point[2]) / (0.01 * scale) if state.grasp_point is not None else 0.0
        features = [float(state.holding), max(0.0, min(1.0, state.steps_left / 50)), min(10.0, max(0.0, goal / (0.01 * scale))), min(10.0, grasp_distance / (0.01 * scale)), max(-10.0, min(10.0, height)), float(state.grasp_point is not None), robo.n_arms / 2.0, structural[0], structural[1], structural[2]]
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
                supported = all([model['lower'][i] - model['margin'] <= features[i] <= model['upper'][i] + model['margin'] for i in range(10)])
                if supported:
                    value = model['coefficients'][0] + sum([model['coefficients'][i + 1] * features[i] for i in range(10)])
                    if value > best:
                        selected = int(version)
                        best = value
    if index in sl_intervention_schedule:
        sl_item = sl_intervention_schedule[index]
        if sl_item['skill'] == skill:
            selected = sl_item['version']
    print('SKILL_ENTRY ' + json.dumps({'index': index, 'skill': skill, 'features': features, 'version': selected, 'step': observed_step, 'arm': arm}, sort_keys=True))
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
    s = robo.state(arm=arg5)
    budget = int(s.steps_left) - 6
    if not s.terminated and (not s.truncated) and s.holding and (budget > 0):
        target = [arg0[arg1], arg0[arg2], arg3]
        clip = min(0.01 * s.world_scale, arg6)
        if clip > 0:
            result = robo.move_to(target, -arg4, arm=arg5, step_clip=clip, max_steps=budget)
            print(result)
    return ()

def sl_f_677bfd7f35c6b170_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    s = robo.state(arm=arg5)
    budget = int(s.steps_left) - 6
    if not s.terminated and (not s.truncated) and s.holding and (budget > 0):
        u = 0.01 * s.world_scale
        target = np.array([arg0[arg1], arg0[arg2], arg3], dtype=float)
        clip = min(u, arg6)
        if clip > 0:
            distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
            if int(math.ceil(distance / clip)) + 1 > budget:
                clip = u
            result = robo.move_to(target.tolist(), -arg4, arm=arg5, step_clip=clip, max_steps=budget)
            print(result)
    return ()

def sl_call_677bfd7f35c6b170(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('677bfd7f35c6b1707751678fb26ba832218adbff9edf62d299b5f6ad1d3d240b', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_677bfd7f35c6b170_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_677bfd7f35c6b170_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_677bfd7f35c6b170_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_7198746182306de6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = np.array(arg0.grasp_point)
    print(robo.move_to([local0[arg1], local0[arg2], arg3], arg4, arm=arg5, target_yaw=arg0.object_yaw + math.pi, step_clip=arg6, max_steps=arg7))
    return (local0,)

def sl_f_7198746182306de6_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = np.array(arg0.grasp_point)
    print(robo.move_to([local0[arg1], local0[arg2], arg3], arg4, arm=arg5, target_yaw=arg0.object_yaw + math.pi, step_clip=arg6, max_steps=arg7))
    return (local0,)

def sl_f_7198746182306de6_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = np.array(arg0.grasp_point)
    print(robo.move_to([local0[arg1], local0[arg2], arg3], arg4, arm=arg5, target_yaw=arg0.object_yaw + math.pi, step_clip=arg6, max_steps=arg7))
    return (local0,)

def sl_call_7198746182306de6(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('7198746182306de6487f9d5dac1196411dbfb8946907e18c425cb21b60702527', arg5, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_7198746182306de6_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_7198746182306de6_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_7198746182306de6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_8228592587c47aae_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(robo.move_to(arg1.tolist(), arg3, arm=arg4, target_yaw=arg0, step_clip=arg5, max_steps=arg6))
    print(robo.set_gripper(True, arm=arg7, steps=arg8))
    print(robo.move_to([arg1[arg9], arg1[arg10], arg2], -arg11, arm=arg12, step_clip=arg13, max_steps=arg14))
    return ()

def sl_f_8228592587c47aae_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(robo.move_to(arg1.tolist(), arg3, arm=arg4, target_yaw=arg0, step_clip=arg5, max_steps=arg6))
    print(robo.set_gripper(True, arm=arg7, steps=arg8))
    print(robo.move_to([arg1[arg9], arg1[arg10], arg2], -arg11, arm=arg12, step_clip=arg13, max_steps=arg14))
    return ()

def sl_f_8228592587c47aae_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(robo.move_to(arg1.tolist(), arg3, arm=arg4, target_yaw=arg0, step_clip=arg5, max_steps=arg6))
    print(robo.set_gripper(True, arm=arg7, steps=arg8))
    print(robo.move_to([arg1[arg9], arg1[arg10], arg2], -arg11, arm=arg12, step_clip=arg13, max_steps=arg14))
    return ()

def sl_call_8228592587c47aae(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    version = sl_decide('8228592587c47aae84617e18b2b2ece6a3c5e20369a4524ab3bf98ca7e654227', arg4, [0.375, 1.0, 0.0])
    if version == 1:
        return sl_f_8228592587c47aae_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)
    if version == 2:
        return sl_f_8228592587c47aae_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)
    return sl_f_8228592587c47aae_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_8fc20f42741a81df_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    print(robo.move_to(arg0.tolist(), arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    print(robo.set_gripper(True, arm=arg5, steps=arg6))
    return ()

def sl_f_8fc20f42741a81df_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    print(robo.move_to(arg0.tolist(), arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    print(robo.set_gripper(True, arm=arg5, steps=arg6))
    return ()

def sl_f_8fc20f42741a81df_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    print(robo.move_to(arg0.tolist(), arg1, arm=arg2, step_clip=arg3, max_steps=arg4))
    print(robo.set_gripper(True, arm=arg5, steps=arg6))
    return ()

def sl_call_8fc20f42741a81df(arg0, arg1, arg2, arg3, arg4, arg5, arg6):
    version = sl_decide('8fc20f42741a81dfeeee39b17af170e1a19366f105c1ab067740e0e1c42e70e1', arg2, [0.25, 1.0, 0.0])
    if version == 1:
        return sl_f_8fc20f42741a81df_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6)
    if version == 2:
        return sl_f_8fc20f42741a81df_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6)
    return sl_f_8fc20f42741a81df_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6)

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

def sl_f_cafe242872682529_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    local0 = arg0.object_yaw
    print(arg5, arg1, arg2, arg3)
    print(robo.move_to_both(arg1.tolist(), arg6, arg2.tolist(), arg7, target_angle0=arg4, target_angle1=local0, step_clip=arg8, max_steps=arg9))
    return (local0,)

def sl_f_cafe242872682529_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    local0 = arg0.object_yaw
    print(arg5, arg1, arg2, arg3)
    print(robo.move_to_both(arg1.tolist(), arg6, arg2.tolist(), arg7, target_angle0=arg4, target_angle1=local0, step_clip=arg8, max_steps=arg9))
    return (local0,)

def sl_f_cafe242872682529_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    local0 = arg0.object_yaw
    print(arg5, arg1, arg2, arg3)
    print(robo.move_to_both(arg1.tolist(), arg6, arg2.tolist(), arg7, target_angle0=arg4, target_angle1=local0, step_clip=arg8, max_steps=arg9))
    return (local0,)

def sl_call_cafe242872682529(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('cafe242872682529873ec721d34f4ad85d406cd9146e0e975154cf03fd5220c5', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_cafe242872682529_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)
    if version == 2:
        return sl_f_cafe242872682529_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)
    return sl_f_cafe242872682529_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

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