sl_intervention_schedule = {4: {'skill': 'b9ca05e1248c4f3d6f54a5e5cd86b173d4a8fa02c6ff8da5c9fd68ea5a67f3b9', 'version': 1}}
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