sl_intervention_schedule = {2: {'skill': 'b9ca05e1248c4f3d6f54a5e5cd86b173d4a8fa02c6ff8da5c9fd68ea5a67f3b9', 'version': 2}}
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

def sl_f_46bc2a635f106e07_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = np.array(arg0.desired_goal)
    print(arg3)
    print(robo.move_to([arg1[arg4], arg1[arg5], arg1[arg6] + arg7 * arg2], gripper=arg8, target_yaw=arg0.object_yaw, step_clip=arg9 * arg2, max_steps=arg10))
    return (local0,)

def sl_f_46bc2a635f106e07_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = np.array(arg0.desired_goal)
    print(arg3)
    print(robo.move_to([arg1[arg4], arg1[arg5], arg1[arg6] + arg7 * arg2], gripper=arg8, target_yaw=arg0.object_yaw, step_clip=arg9 * arg2, max_steps=arg10))
    return (local0,)

def sl_f_46bc2a635f106e07_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    local0 = np.array(arg0.desired_goal)
    print(arg3)
    print(robo.move_to([arg1[arg4], arg1[arg5], arg1[arg6] + arg7 * arg2], gripper=arg8, target_yaw=arg0.object_yaw, step_clip=arg9 * arg2, max_steps=arg10))
    return (local0,)

def sl_call_46bc2a635f106e07(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    version = sl_decide('46bc2a635f106e07eff5652a0aca4416ccecbaf0ee6f67eb7a95a6cd4d4004de', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_46bc2a635f106e07_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)
    if version == 2:
        return sl_f_46bc2a635f106e07_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)
    return sl_f_46bc2a635f106e07_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_a0ec123e122720d9_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    print(robo.set_gripper(True, steps=arg6))
    print(robo.move_to([arg0[arg7], arg0[arg8], arg0[arg9] + arg10 * arg2], gripper=-arg11, max_steps=arg12))
    return ()

def sl_f_a0ec123e122720d9_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    print(robo.set_gripper(True, steps=arg6))
    print(robo.move_to([arg0[arg7], arg0[arg8], arg0[arg9] + arg10 * arg2], gripper=-arg11, max_steps=arg12))
    return ()

def sl_f_a0ec123e122720d9_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    print(robo.set_gripper(True, steps=arg6))
    print(robo.move_to([arg0[arg7], arg0[arg8], arg0[arg9] + arg10 * arg2], gripper=-arg11, max_steps=arg12))
    return ()

def sl_call_a0ec123e122720d9(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    version = sl_decide('a0ec123e122720d9361683f26900afbde8a1ae1bca76805a5e621e7df0117240', 0, [0.375, 1.0, 0.0])
    if version == 1:
        return sl_f_a0ec123e122720d9_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)
    if version == 2:
        return sl_f_a0ec123e122720d9_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)
    return sl_f_a0ec123e122720d9_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)

def sl_f_b9ca05e1248c4f3d_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), gripper=-arg2, step_clip=arg3 * arg1, max_steps=arg4))
    return ()

def sl_f_b9ca05e1248c4f3d_v1(arg0, arg1, arg2, arg3, arg4):
    s = robo.state()
    if not s.terminated and (not s.truncated) and (s.steps_left > 0) and s.holding:
        clip = min(0.01 * s.world_scale, arg3 * arg1)
        if clip > 0:
            result = robo.move_to(arg0.tolist(), gripper=-arg2, step_clip=clip, max_steps=int(s.steps_left))
            print(result)
    return ()

def sl_f_b9ca05e1248c4f3d_v2(arg0, arg1, arg2, arg3, arg4):
    s = robo.state()
    for attempt in range(2):
        if s.terminated or s.truncated or (not s.holding) or (s.steps_left <= 0):
            break
        u = 0.01 * s.world_scale
        clip = min(u, arg3 * arg1)
        if clip <= 0:
            break
        target = np.array(arg0, dtype=float) + np.array(s.tip_pos) - np.array(s.achieved_goal)
        distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
        estimate = max(int(arg4), int(math.ceil(distance / clip)) + 2)
        budget = min(int(s.steps_left), estimate)
        result = robo.move_to(target.tolist(), gripper=-arg2, step_clip=clip, max_steps=budget)
        print(result)
        if result.terminated or result.truncated or attempt == 1:
            break
        if not result.reached and result.steps_used < budget:
            break
        s = robo.state()
    return ()

def sl_call_b9ca05e1248c4f3d(arg0, arg1, arg2, arg3, arg4):
    version = sl_decide('b9ca05e1248c4f3d6f54a5e5cd86b173d4a8fa02c6ff8da5c9fd68ea5a67f3b9', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_b9ca05e1248c4f3d_v1(arg0, arg1, arg2, arg3, arg4)
    if version == 2:
        return sl_f_b9ca05e1248c4f3d_v2(arg0, arg1, arg2, arg3, arg4)
    return sl_f_b9ca05e1248c4f3d_v0(arg0, arg1, arg2, arg3, arg4)
s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal, = sl_call_46bc2a635f106e07(s, g, u, 'Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, goal ~3; total ~33.', 0, 1, 2, 2.5, 1, 0.8, 12)