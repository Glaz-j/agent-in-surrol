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


def sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    print(robo.move_to(arg0, arg2, arm=arg3, step_clip=arg4, max_steps=arg5))
    print(robo.set_gripper(True, arm=arg6, steps=arg7))
    print(robo.move_to([arg0[arg8], arg0[arg9], arg1], -arg10, arm=arg11, step_clip=arg12, max_steps=arg13))
    print(robo.state(arg14))
    return ()

def sl_call_0cf0c94357f273fc(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14):
    version = sl_decide('0cf0c94357f273fc57ecd6c17ca4ac932c3f28e6c35024d069408ecbe77a61ec', arg3, [0.375, 1.0, 1.0])
    return sl_f_0cf0c94357f273fc_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14)

def sl_f_197a3f75af9c48b5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    local0 = robo.state(arg0)
    local1 = np.array(local0.grasp_point)
    print(robo.move_to([local1[arg1], local1[arg2], arg3], arg4, arm=arg5, target_yaw=local0.object_yaw + math.pi, step_clip=arg6, max_steps=arg7))
    print(robo.move_to(local1, arg8, arm=arg9, step_clip=arg10, max_steps=arg11))
    print(robo.set_gripper(True, arm=arg12, steps=arg13))
    print(robo.state(arg14))
    print(robo.state(arg15))
    return (local0, local1)

def sl_call_197a3f75af9c48b5(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15):
    version = sl_decide('197a3f75af9c48b51ddaf6b02bc406bef5e22f1515b90cde152e5bd3d68b871e', 0, [0.375, 1.0, 1.0])
    return sl_f_197a3f75af9c48b5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10, arg11, arg12, arg13, arg14, arg15)

def sl_f_99394acfc97628c5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    local0 = arg0.object_yaw
    print(robo.move_to_both(arg1, arg4, arg2, arg5, target_angle0=arg3, target_angle1=local0, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    print(robo.state(arg9))
    return (local0,)

def sl_call_99394acfc97628c5(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('99394acfc97628c54ad5e7e9976da0761514f849eb44f314ebe00190f44024f6', 0, [0.125, 0.0, 1.0])
    return sl_f_99394acfc97628c5_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_a0e13103d62a45c0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    local0 = robo.state(arg0)
    local1 = np.array(local0.place_point)
    print(robo.move_to([local1[arg1], local1[arg2], local0.tip_pos[arg3]], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    return (local0, local1)

def sl_call_a0e13103d62a45c0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    version = sl_decide('a0e13103d62a45c087745e127b31817776b26f0fe2208ab75f1f9176be289b0a', 0, [0.125, 0.0, 1.0])
    return sl_f_a0e13103d62a45c0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8)

def sl_f_cbe49d5ed84f4ad6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    print(robo.move_to([arg2, -arg3, arg4], arg5, arm=arg6, step_clip=arg7, max_steps=arg8))
    print(robo.state(arg9))
    print(robo.state(arg10))
    return ()

def sl_call_cbe49d5ed84f4ad6(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10):
    version = sl_decide('cbe49d5ed84f4ad6b49f55d745a73c649889aa645c9efe6cb3de4602ebaf3435', arg0, [0.25, 1.0, 1.0])
    return sl_f_cbe49d5ed84f4ad6_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9, arg10)

def sl_f_dc04a9a10a1256d0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    print(robo.move_to([arg2[arg3], arg0, arg1], -arg4, arm=arg5, step_clip=arg6, max_steps=arg7))
    print(robo.state(arg8))
    print(robo.state(arg9))
    return ()

def sl_call_dc04a9a10a1256d0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9):
    version = sl_decide('dc04a9a10a1256d0b9df32b58488620ac2e78c9231d01dbde35f908d34c0fd37', arg5, [0.125, 0.0, 1.0])
    return sl_f_dc04a9a10a1256d0_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8, arg9)

def sl_f_e195707f802d97c8_v0(arg0, arg1, arg2):
    print(robo.set_gripper(False, arm=arg0, steps=arg1))
    print(robo.state(arg2))
    return ()

def sl_call_e195707f802d97c8(arg0, arg1, arg2):
    version = sl_decide('e195707f802d97c89070e9104ed3f80f17f9a953d76d88cdc9677ea159c0f347', arg0, [0.125, 1.0, 1.0])
    return sl_f_e195707f802d97c8_v0(arg0, arg1, arg2)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)