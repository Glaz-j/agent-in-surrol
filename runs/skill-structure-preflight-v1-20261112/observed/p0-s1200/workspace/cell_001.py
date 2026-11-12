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


def sl_f_03996fca5fca7a17_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), gripper=-arg2, step_clip=arg3 * arg1, max_steps=arg4))
    print(robo.state())
    return ()

def sl_call_03996fca5fca7a17(arg0, arg1, arg2, arg3, arg4):
    version = sl_decide('03996fca5fca7a177867f8631e0cb12498807d0492c613228ae1c3fb24574f33', 0, [0.125, 0.0, 1.0])
    return sl_f_03996fca5fca7a17_v0(arg0, arg1, arg2, arg3, arg4)

def sl_f_389e629ba7fd7cde_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    print(robo.move_to(arg0.tolist(), gripper=arg3, target_yaw=arg1.object_yaw, step_clip=arg4 * arg2, max_steps=arg5))
    print(robo.set_gripper(True, steps=arg6))
    print(robo.move_to([arg0[arg7], arg0[arg8], arg0[arg9] + arg10 * arg2], gripper=-arg11, max_steps=arg12))
    print(robo.state())
    return ()

def sl_call_389e629ba7fd7cde(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12):
    version = sl_decide('389e629ba7fd7cdea05b540514248329f5a9bd8d487cf945a775d75ff44c8680', 0, [0.375, 1.0, 1.0])
    return sl_f_389e629ba7fd7cde_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12)

def sl_f_c612193a61a42d75_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = robo.state()
    print(local0)
    local1 = arg0 * local0.world_scale
    local2 = np.array(local0.grasp_point)
    local3 = np.array(local0.desired_goal)
    print(arg1)
    print(robo.move_to([local2[arg2], local2[arg3], local2[arg4] + arg5 * local1], gripper=arg6, target_yaw=local0.object_yaw, step_clip=arg7 * local1, max_steps=arg8))
    return (local0, local1, local2, local3)

def sl_call_c612193a61a42d75(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('c612193a61a42d75819189f3294f9a7a10a774a24ff6a34209e4b634fdd4d35e', 0, [0.125, 0.0, 1.0])
    return sl_f_c612193a61a42d75_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

s, u, g, goal = sl_call_c612193a61a42d75(0.01, 'Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, goal ~3; total ~33.', 0, 1, 2, 2.5, 1, 0.8, 12)