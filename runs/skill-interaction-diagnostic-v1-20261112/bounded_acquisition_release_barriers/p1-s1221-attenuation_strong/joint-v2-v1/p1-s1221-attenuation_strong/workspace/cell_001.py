sl_intervention_schedule = {2: {'skill': 'de9aa01c9c66a5f3bb0a8cdaba74cfba55e6ba5644773f18228ffa4bee5c4cd0', 'version': 2}, 3: {'skill': '9e49751a85f4bfa04067499e627eae63a6c816ab245c00fd90fd449f2b0dedd2', 'version': 1}}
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

def sl_f_7ee40978828d0ddc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.move_to(arg1.tolist(), gripper=arg4, target_yaw=arg0, step_clip=arg5 * arg2, max_steps=arg6))
    print(robo.set_gripper(True, steps=arg7))
    print(robo.move_to([arg1[arg8], arg1[arg9], arg3], gripper=-arg10, max_steps=arg11))
    return ()

def sl_f_7ee40978828d0ddc_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.move_to(arg1.tolist(), gripper=arg4, target_yaw=arg0, step_clip=arg5 * arg2, max_steps=arg6))
    print(robo.set_gripper(True, steps=arg7))
    print(robo.move_to([arg1[arg8], arg1[arg9], arg3], gripper=-arg10, max_steps=arg11))
    return ()

def sl_f_7ee40978828d0ddc_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(robo.move_to(arg1.tolist(), gripper=arg4, target_yaw=arg0, step_clip=arg5 * arg2, max_steps=arg6))
    print(robo.set_gripper(True, steps=arg7))
    print(robo.move_to([arg1[arg8], arg1[arg9], arg3], gripper=-arg10, max_steps=arg11))
    return ()

def sl_call_7ee40978828d0ddc(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    version = sl_decide('7ee40978828d0ddce065cff7edce166f6013821c096b06b124f42c08a90b8aec', 0, [0.375, 1.0, 0.0])
    if version == 1:
        return sl_f_7ee40978828d0ddc_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)
    if version == 2:
        return sl_f_7ee40978828d0ddc_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)
    return sl_f_7ee40978828d0ddc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

def sl_f_885bebe75ae19c39_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(arg4, arg0)
    print(robo.move_to([arg2[arg5], arg2[arg6], arg2[arg7] + arg8 * arg3], gripper=arg9, target_yaw=arg1, step_clip=arg10 * arg3, max_steps=arg11))
    return ()

def sl_f_885bebe75ae19c39_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(arg4, arg0)
    print(robo.move_to([arg2[arg5], arg2[arg6], arg2[arg7] + arg8 * arg3], gripper=arg9, target_yaw=arg1, step_clip=arg10 * arg3, max_steps=arg11))
    return ()

def sl_f_885bebe75ae19c39_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    print(arg4, arg0)
    print(robo.move_to([arg2[arg5], arg2[arg6], arg2[arg7] + arg8 * arg3], gripper=arg9, target_yaw=arg1, step_clip=arg10 * arg3, max_steps=arg11))
    return ()

def sl_call_885bebe75ae19c39(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11):
    version = sl_decide('885bebe75ae19c394d9f55882261a6cf5a76ae7a54cc188aad5eaeee8e411b67', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_885bebe75ae19c39_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)
    if version == 2:
        return sl_f_885bebe75ae19c39_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)
    return sl_f_885bebe75ae19c39_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11)

def sl_f_9e49751a85f4bfa0_v0(arg0):
    print(robo.set_gripper(False, steps=arg0))
    return ()

def sl_f_9e49751a85f4bfa0_v1(arg0):
    s = robo.state()
    if not s.terminated and (not s.truncated) and s.holding and (s.place_point is not None):
        u = 0.01 * s.world_scale
        horizontal_error = float(np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(s.place_point[:2])))
        release_steps = min(int(arg0), int(s.steps_left), 20)
        if horizontal_error <= 0.1 * u and release_steps >= 4:
            print(robo.set_gripper(False, steps=release_steps))
    return ()

def sl_f_9e49751a85f4bfa0_v2(arg0):
    s = robo.state()
    reserve = min(20, max(4, int(arg0)))
    if not s.terminated and (not s.truncated) and s.holding and (s.place_point is not None):
        u = 0.01 * s.world_scale
        error = float(np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(s.place_point[:2])))
        if error > 0.1 * u and s.steps_left > reserve:
            target = [s.place_point[0], s.place_point[1], s.tip_pos[2]]
            budget = int(s.steps_left) - reserve
            clip = 0.4 * u
            if int(math.ceil(error / clip)) + 1 > budget:
                clip = u
            result = robo.move_to(target, gripper=-1, step_clip=clip, max_steps=budget)
            print(result)
            if result.terminated or result.truncated:
                return ()
            s = robo.state()
        if not s.terminated and (not s.truncated) and s.holding and (s.place_point is not None):
            error = float(np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(s.place_point[:2])))
            if error <= 0.1 * u and s.steps_left >= reserve:
                print(robo.set_gripper(False, steps=reserve))
    return ()

def sl_call_9e49751a85f4bfa0(arg0):
    version = sl_decide('9e49751a85f4bfa04067499e627eae63a6c816ab245c00fd90fd449f2b0dedd2', 0, [0.125, 1.0, 0.0])
    if version == 1:
        return sl_f_9e49751a85f4bfa0_v1(arg0)
    if version == 2:
        return sl_f_9e49751a85f4bfa0_v2(arg0)
    return sl_f_9e49751a85f4bfa0_v0(arg0)

def sl_f_de9aa01c9c66a5f3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(robo.move_to([arg1[arg3], arg1[arg4], arg0], gripper=-arg5, step_clip=arg6 * arg2, max_steps=arg7))
    return ()

def sl_f_de9aa01c9c66a5f3_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    s = robo.state()
    reserve = 4
    budget = int(s.steps_left) - reserve
    if not s.terminated and (not s.truncated) and s.holding and (budget > 0):
        target = [arg1[arg3], arg1[arg4], arg0]
        clip = min(0.01 * s.world_scale, arg6 * arg2)
        if clip > 0:
            result = robo.move_to(target, gripper=-arg5, step_clip=clip, max_steps=budget)
            print(result)
    return ()

def sl_f_de9aa01c9c66a5f3_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    s = robo.state()
    reserve = 6
    budget = int(s.steps_left) - reserve
    if not s.terminated and (not s.truncated) and s.holding and (budget > 0):
        u = 0.01 * s.world_scale
        target = np.array([arg1[arg3], arg1[arg4], arg0], dtype=float)
        clip = min(u, arg6 * arg2)
        if clip > 0:
            distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
            if int(math.ceil(distance / clip)) + 1 > budget:
                clip = u
            result = robo.move_to(target.tolist(), gripper=-arg5, step_clip=clip, max_steps=budget)
            print(result)
    return ()

def sl_call_de9aa01c9c66a5f3(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('de9aa01c9c66a5f3bb0a8cdaba74cfba55e6ba5644773f18228ffa4bee5c4cd0', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_de9aa01c9c66a5f3_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_de9aa01c9c66a5f3_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_de9aa01c9c66a5f3_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
sl_call_885bebe75ae19c39(high, yaw, g, u, 'Plan: hover and align ~10 steps; descend ~9; close 4; lift ~9; transport ~6; release 6. high=', 0, 1, 2, 2.5, 1, 0.8, 13)