import json
sl_policy = {'kind': 'fixed', 'version': 2}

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


def sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return (robo.move_to(xyz=arg0, gripper=arg1, arm=arg2, target_yaw=arg3, target_pitch=arg4, tol=arg5, step_clip=arg6, max_steps=arg7),)

def sl_f_24c7ec86a06a8ada_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    budget = arg7
    if arg1 < 0 and arg3 is None and (arg4 is None) and (arg7 > 0):
        s = robo.state(arm=arg2)
        if s.holding and (not s.terminated) and (not s.truncated):
            u = 0.01 * s.world_scale
            tolerance = 0.02 * u if arg5 is None else arg5
            clip = 0.4 * u if arg6 is None else arg6
            target = np.array(arg0, dtype=float)
            goal = np.array(s.desired_goal, dtype=float)
            tip = np.array(s.tip_pos, dtype=float)
            place = None if s.place_point is None else np.array(s.place_point, dtype=float)
            gate = max(2.0 * tolerance, 0.04 * u)
            fixture = place is not None and float(np.linalg.norm(place - goal)) > gate
            direct = not fixture and float(np.linalg.norm(target - goal)) <= gate
            placing = fixture and float(np.linalg.norm(target[:2] - place[:2])) <= gate and (target[2] >= place[2] + u)
            if (direct or placing) and tolerance > 0 and (0 < clip <= u):
                distance = float(np.linalg.norm(target - tip))
                needed = int(math.ceil(max(0.0, distance - tolerance) / clip)) + 2
                reserve = 4 if placing else 0
                available = max(0, s.steps_left - reserve)
                if needed > arg7 and available > arg7:
                    budget = min(needed, available)
    result = robo.move_to(xyz=arg0, gripper=arg1, arm=arg2, target_yaw=arg3, target_pitch=arg4, tol=arg5, step_clip=arg6, max_steps=budget)
    return (result,)

def sl_f_24c7ec86a06a8ada_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    budget = arg7
    speed = arg6
    if arg1 < 0 and arg3 is None and (arg4 is None) and (arg7 > 0):
        s = robo.state(arm=arg2)
        if s.holding and (not s.terminated) and (not s.truncated):
            u = 0.01 * s.world_scale
            tolerance = 0.02 * u if arg5 is None else arg5
            clip = 0.4 * u if arg6 is None else arg6
            target = np.array(arg0, dtype=float)
            goal = np.array(s.desired_goal, dtype=float)
            tip = np.array(s.tip_pos, dtype=float)
            place = None if s.place_point is None else np.array(s.place_point, dtype=float)
            gate = max(2.0 * tolerance, 0.04 * u)
            fixture = place is not None and float(np.linalg.norm(place - goal)) > gate
            direct = not fixture and float(np.linalg.norm(target - goal)) <= gate
            placing = fixture and float(np.linalg.norm(target[:2] - place[:2])) <= gate and (target[2] >= place[2] + u)
            if (direct or placing) and tolerance > 0 and (0 < clip <= u):
                distance = max(0.0, float(np.linalg.norm(target - tip)) - tolerance)
                needed = int(math.ceil(distance / clip)) + 2
                reserve = 6 if placing else 0
                available = max(0, s.steps_left - reserve)
                if placing and needed > available and (available >= 3) and (distance > tolerance):
                    faster = min(u, max(clip, distance / (available - 1)))
                    if faster > clip:
                        speed = faster
                        clip = faster
                        needed = int(math.ceil(distance / clip)) + 2
                if needed > arg7 and available > arg7:
                    budget = min(needed, available)
    result = robo.move_to(xyz=arg0, gripper=arg1, arm=arg2, target_yaw=arg3, target_pitch=arg4, tol=arg5, step_clip=speed, max_steps=budget)
    return (result,)

def sl_call_24c7ec86a06a8ada(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('24c7ec86a06a8ada5bdfdece633a88619f4f4d8b74d2d6481dde8d13af97cdf6', arg2, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_24c7ec86a06a8ada_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    if version == 2:
        return sl_f_24c7ec86a06a8ada_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)
    return sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_42aea6d81085a710_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return (robo.move_to_both(xyz0=arg0, gripper0=arg1, xyz1=arg2, gripper1=arg3, target_angle0=arg4, target_angle1=arg5, tol=arg6, step_clip=arg7, max_steps=arg8),)

def sl_f_42aea6d81085a710_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return (robo.move_to_both(xyz0=arg0, gripper0=arg1, xyz1=arg2, gripper1=arg3, target_angle0=arg4, target_angle1=arg5, tol=arg6, step_clip=arg7, max_steps=arg8),)

def sl_f_42aea6d81085a710_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    return (robo.move_to_both(xyz0=arg0, gripper0=arg1, xyz1=arg2, gripper1=arg3, target_angle0=arg4, target_angle1=arg5, tol=arg6, step_clip=arg7, max_steps=arg8),)

def sl_call_42aea6d81085a710(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('42aea6d81085a710da6b2d66775403a67feaa81a889a530a3faf8e4b72a47028', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_42aea6d81085a710_v1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    if version == 2:
        return sl_f_42aea6d81085a710_v2(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)
    return sl_f_42aea6d81085a710_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_8ec1f2bacad6e69f_v0(arg0, arg1, arg2):
    return (robo.set_gripper(close=arg0, arm=arg1, steps=arg2),)

def sl_f_8ec1f2bacad6e69f_v1(arg0, arg1, arg2):
    steps = arg2
    if not arg0 and 1 < arg2 <= 20:
        s = robo.state(arm=arg1)
        if s.holding and (not s.terminated) and (not s.truncated) and (s.place_point is not None):
            u = 0.01 * s.world_scale
            place = np.array(s.place_point, dtype=float)
            goal = np.array(s.desired_goal, dtype=float)
            tip = np.array(s.tip_pos, dtype=float)
            fixture = float(np.linalg.norm(place - goal)) > 0.04 * u
            aligned = float(np.linalg.norm(tip[:2] - place[:2])) <= 0.1 * u
            if fixture and aligned and (tip[2] >= place[2] + u) and (0 < s.steps_left < steps):
                steps = s.steps_left
    result = robo.set_gripper(close=arg0, arm=arg1, steps=steps)
    return (result,)

def sl_f_8ec1f2bacad6e69f_v2(arg0, arg1, arg2):
    steps = arg2
    if not arg0 and 1 < arg2 <= 20:
        s = robo.state(arm=arg1)
        if s.holding and (not s.terminated) and (not s.truncated) and (s.place_point is not None):
            u = 0.01 * s.world_scale
            place = np.array(s.place_point, dtype=float)
            goal = np.array(s.desired_goal, dtype=float)
            tip = np.array(s.tip_pos, dtype=float)
            fixture = float(np.linalg.norm(place - goal)) > 0.04 * u
            aligned = float(np.linalg.norm(tip[:2] - place[:2])) <= 0.1 * u
            if fixture and aligned and (tip[2] >= place[2] + u) and (0 < s.steps_left < steps):
                steps = s.steps_left
    result = robo.set_gripper(close=arg0, arm=arg1, steps=steps)
    return (result,)

def sl_call_8ec1f2bacad6e69f(arg0, arg1, arg2):
    version = sl_decide('8ec1f2bacad6e69f2de64302fd8063cf384c0c9f7a4b0fbd8bbf013a841cd5c0', arg1, [0.125, 1.0, 0.0])
    if version == 1:
        return sl_f_8ec1f2bacad6e69f_v1(arg0, arg1, arg2)
    if version == 2:
        return sl_f_8ec1f2bacad6e69f_v2(arg0, arg1, arg2)
    return sl_f_8ec1f2bacad6e69f_v0(arg0, arg1, arg2)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)