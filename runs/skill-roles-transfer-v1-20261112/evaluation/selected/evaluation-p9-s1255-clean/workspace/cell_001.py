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
        state = robo.state()
        scale = max(0.000001, state.world_scale)
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        features = [0.0, max(0.0,min(1.0,state.steps_left / 50)), min(10.0,max(0.0,goal/(0.01*scale))), 0.0, 0.0, 0.0, 0.0, structural[0], structural[1], structural[2]]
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


def sl_f_cb4fdc39cd6240fe_v0(arg0, arg1, arg2, arg3):
    return (robo.move_to(xyz=arg0, tol=arg1, step_clip=arg2, max_steps=arg3),)

def sl_f_cb4fdc39cd6240fe_v1(arg0, arg1, arg2, arg3):
    return (robo.move_to(xyz=arg0, tol=arg1, step_clip=arg2, max_steps=arg3),)

def sl_f_cb4fdc39cd6240fe_v2(arg0, arg1, arg2, arg3):
    return (robo.move_to(xyz=arg0, tol=arg1, step_clip=arg2, max_steps=arg3),)

def sl_call_cb4fdc39cd6240fe(arg0, arg1, arg2, arg3):
    version = sl_decide('cb4fdc39cd6240fef47351b0929b2ce012749ac21645e99e461bd22c810d4cfd', 0, [0.125, 0.0, 0.0])
    if version == 1:
        return sl_f_cb4fdc39cd6240fe_v1(arg0, arg1, arg2, arg3)
    if version == 2:
        return sl_f_cb4fdc39cd6240fe_v2(arg0, arg1, arg2, arg3)
    return sl_f_cb4fdc39cd6240fe_v0(arg0, arg1, arg2, arg3)

st = robo.state()
print(st)
if st.mode == 'move' and (not st.terminated):
    print(sl_call_cb4fdc39cd6240fe(arg0=list(st.desired_goal), arg2=0.01 * st.world_scale, arg1=0.2 * st.success_radius, arg3=min(40, st.steps_left))[0])