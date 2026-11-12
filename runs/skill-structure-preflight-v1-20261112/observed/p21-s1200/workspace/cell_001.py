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


def sl_f_3c2ccfb9fee7ee6f_v0(arg0, arg1, arg2, arg3, arg4):
    print(robo.move_to(arg0.tolist(), gripper=arg2, step_clip=arg3 * arg1, max_steps=arg4))
    print(robo.state())
    return ()

def sl_call_3c2ccfb9fee7ee6f(arg0, arg1, arg2, arg3, arg4):
    version = sl_decide('3c2ccfb9fee7ee6f8029dc1701a1481ca5821319c7d6f78345b6eb68a90e65a7', 0, [0.125, 0.0, 1.0])
    return sl_f_3c2ccfb9fee7ee6f_v0(arg0, arg1, arg2, arg3, arg4)

def sl_f_9e15cc43a78335f4_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    local0 = robo.state()
    print(local0)
    local1 = np.array(local0.desired_goal)
    local2 = arg0 * local0.world_scale
    print(robo.move_to([local1[arg1], local1[arg2], local1[arg3] + arg4 * local2], gripper=arg5, step_clip=arg6 * local2, max_steps=arg7))
    return (local0, local1, local2)

def sl_call_9e15cc43a78335f4(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    version = sl_decide('9e15cc43a78335f4935b948ba8c5011ddac13dadf8b5a09e25d479cdbf57be0d', 0, [0.125, 0.0, 1.0])
    return sl_f_9e15cc43a78335f4_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

s, g, u = sl_call_9e15cc43a78335f4(0.01, 0, 1, 2, 1, 1, 1, 15)