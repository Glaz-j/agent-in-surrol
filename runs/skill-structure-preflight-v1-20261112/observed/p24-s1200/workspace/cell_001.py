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


def sl_f_70a7c4a4229e5e09_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(arg4, robo.move_to(arg0.tolist(), gripper=arg5, target_yaw=arg1.object_yaw, step_clip=arg6 * arg2, max_steps=arg7))
    print(arg8, robo.set_gripper(True, steps=arg9))
    print(arg10, robo.move_to([arg0[arg11], arg0[arg12], arg3], gripper=-arg13, max_steps=arg14))
    print(robo.state())
    return ()

def sl_call_70a7c4a4229e5e09(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    version = sl_decide('70a7c4a4229e5e09cce4a6b9b0e2573de36b4d7a84fcc3f46f7d07ee549cc925', 0, [0.375, 1.0, 1.0])
    return sl_f_70a7c4a4229e5e09_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_79858d639d1731a0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    local0 = robo.state()
    print(local0)
    local1 = arg0 * local0.world_scale
    local2 = np.array(local0.grasp_point)
    local3 = np.array(local0.place_point)
    local4 = local2[arg1] + arg2 * local1
    print(arg3)
    print(robo.move_to([local2[arg4], local2[arg5], local2[arg6] + arg7 * local1], gripper=arg8, target_yaw=local0.object_yaw, step_clip=local1, max_steps=arg9))
    return (local0, local1, local2, local3, local4)

def sl_call_79858d639d1731a0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('79858d639d1731a0694277c536ed23af6622be3be578be1443a08a893e4ecda8', 0, [0.125, 0.0, 1.0])
    return sl_f_79858d639d1731a0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    print(arg3, robo.move_to([arg1[arg4], arg1[arg5], arg0], gripper=-arg6, step_clip=arg7 * arg2, max_steps=arg8))
    return ()

def sl_call_c5e19a829820817e(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('c5e19a829820817ed2e13f6401830313c386ac35a245b39487625036f0383902', 0, [0.125, 0.0, 0.0])
    return sl_f_c5e19a829820817e_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_c9ed29d398c017a2_v0(arg0, arg1):
    print(arg0, robo.set_gripper(False, steps=arg1))
    return ()

def sl_call_c9ed29d398c017a2(arg0, arg1):
    version = sl_decide('c9ed29d398c017a2dfc2a2b6275524352d3756adf829c2726bdf4b3cabcde524', 0, [0.125, 1.0, 0.0])
    return sl_f_c9ed29d398c017a2_v0(arg0, arg1)

s, u, g, p, high = sl_call_79858d639d1731a0(0.01, 2, 3.5, 'Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.', 0, 1, 2, 2.5, 1, 15)