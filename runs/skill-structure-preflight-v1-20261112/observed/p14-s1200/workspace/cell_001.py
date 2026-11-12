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


def sl_f_1e93303ec3df663b_v0(arg0, arg1):
    print(arg0, robo.set_gripper(False, steps=arg1))
    print(robo.state())
    return ()

def sl_call_1e93303ec3df663b(arg0, arg1):
    version = sl_decide('1e93303ec3df663bdfaa9cbd5cbbbc7328230cd9e6989fc56e4c3ec0770ad026', 0, [0.125, 1.0, 1.0])
    return sl_f_1e93303ec3df663b_v0(arg0, arg1)

def sl_f_5b4071b95b9e0dc1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    print(arg2, robo.move_to([arg1[arg3], arg1[arg4], arg0], -arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state())
    return ()

def sl_call_5b4071b95b9e0dc1(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('5b4071b95b9e0dc14412763ac289fe7d5c6498380e73439d3548feef571cae2b', 0, [0.125, 0.0, 1.0])
    return sl_f_5b4071b95b9e0dc1_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_d21fe888de082e52_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(arg4, robo.move_to(arg1.tolist(), arg5, target_yaw=arg0, step_clip=arg6 * arg2, max_steps=arg7))
    print(arg8, robo.set_gripper(True, steps=arg9))
    print(arg10, robo.move_to([arg1[arg11], arg1[arg12], arg3], -arg13, max_steps=arg14))
    print(robo.state())
    return ()

def sl_call_d21fe888de082e52(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    version = sl_decide('d21fe888de082e529cb51a116d40f09704f6defb62fc9dbe4bb8eadb0fa16f39', 0, [0.375, 1.0, 1.0])
    return sl_f_d21fe888de082e52_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_db13f81d0de8b227_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg1[arg3], arg1[arg4], arg1[arg5] + arg6 * arg2], arg7, target_yaw=arg0, step_clip=arg8 * arg2, max_steps=arg9))
    return ()

def sl_call_db13f81d0de8b227(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('db13f81d0de8b227b0dead890d0e4da030ba422cf25a5fc7b3b823b9dba66784', 0, [0.125, 0.0, 0.0])
    return sl_f_db13f81d0de8b227_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
place = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('plan hover/descent/close/lift/transport/drop; estimated 45 steps', 'high', high)
sl_call_db13f81d0de8b227(yaw, g, u, 0, 1, 2, 2.5, 1, 0.8, 16)