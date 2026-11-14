def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('gripper', 0) > 0 and args.get('target_yaw') != None and (args.get('target_pitch') == None)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    obs = robo.state(arm=args.get('arm', 0))
    if not obs.holding:
        current_yaw = obs.tip_euler[2]
        delta = (float(args['target_yaw']) - current_yaw + math.pi / 2) % math.pi - math.pi / 2
        values['target_yaw'] = current_yaw + delta
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', 0) > 0 and (args.get('target_yaw') != None or group.get('has_grip', False)) or False

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm_index = args.get('arm', 0)
    obs = robo.state(arm=arm_index)
    unit = 0.01 * obs.world_scale
    contact = False
    memory['contact_ready'] = False
    if not obs.holding and args.get('target_yaw') != None and (args.get('target_pitch') == None):
        current_yaw = obs.tip_euler[2]
        delta = (float(args['target_yaw']) - current_yaw + math.pi / 2) % math.pi - math.pi / 2
        values['target_yaw'] = current_yaw + delta
    if not obs.holding and obs.n_arms == 1 and (obs.grasp_point != None) and (obs.place_point != None) and (args.get('target_pitch') == None):
        fixture_offset = np.linalg.norm(np.array(obs.place_point[:2]) - np.array(obs.desired_goal[:2]))
        contact_distance = np.linalg.norm(np.array(args['xyz']) - np.array(obs.grasp_point))
        if fixture_offset > 0.02 * unit and contact_distance <= 0.4 * unit:
            values['xyz'] = list(obs.grasp_point)
            contact = True
    result = original(values)
    memory['contact_arm'] = arm_index
    memory['contact_ready'] = contact and result.reached and (not result.terminated) and (not result.truncated)
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return args.get('close', True) and memory.get('contact_ready', False) and (args.get('arm', 0) == memory.get('contact_arm', -1))

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    memory['contact_ready'] = False
    result = original(values)
    if not result.terminated and (not result.truncated) and (not result.grasp_constraint) and (result.jaw_opening_final < 0.05):
        arm_index = args.get('arm', 0)
        obs = robo.state(arm=arm_index)
        unit = 0.01 * obs.world_scale
        if obs.n_arms == 1 and (not obs.holding) and (obs.grasp_point != None) and (obs.steps_left >= 28) and (np.linalg.norm(np.array(obs.tip_pos) - np.array(obs.grasp_point)) <= 0.5 * unit):
            retry_target = list(obs.grasp_point)
            opened = robo.set_gripper(False, arm=arm_index, steps=1)
            if not opened.terminated and (not opened.truncated):
                aligned = robo.move_to(retry_target, gripper=1.0, arm=arm_index, step_clip=0.3 * unit, max_steps=3)
                if aligned.reached and (not aligned.terminated) and (not aligned.truncated):
                    result = robo.set_gripper(True, arm=arm_index, steps=4)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'s2r2_fixture_contact_closure_recovery': {'scope': 'psm', 'coefficients': [-0.021898111030365108, 0.012236807693874016, -0.05884512260285242, -0.024195343460992533, 0.009777222086253683, -0.03110213423328683, 0.03904537085168998, 0.0, 0.06259815572404732, -0.01349484461116989, 0.01349482271305909, 0.0, 0.017688394723957033, 0.05855869404351632, 0.0, 0.0, -0.022390159342039036], 'lower': [0.0, 0.2, 1.0662, 0.0, -5.788400000000005, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.25, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 22, 'scene_clusters': 12}, 's2r2_nearest_declared_yaw': {'scope': 'psm', 'coefficients': [-0.07472312622897827, 0.024370847906040296, -0.062706909354424, -0.018725931831530537, 0.012881502614838832, -0.026733379997090283, 0.05066622239109336, 0.0, 0.07153186286342864, -7.47231262407109e-08, 0.0, 0.0, 0.020713534673814517, 0.05547793518112611, 0.0, 0.0, -0.025912990738765303], 'lower': [0.0, 0.28, 1.0662, 0.11805812127931516, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.25, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 22, 'scene_clusters': 12}}, 'threshold': 0.0}
hs_version_scopes = {'s2r2_nearest_declared_yaw': 'psm', 's2r2_fixture_contact_closure_recovery': 'psm'}
hs_counter = [0]

def hs_choose(context, method, args):
    if context['version'] is not None:
        return context['version']
    index = hs_counter[0]
    hs_counter[0] += 1
    context['index'] = index
    group = context['group']
    selected = 'original'
    features = None
    observed_step = None
    applicable_models = [key for key in hs_policy.get('models', {}) if hs_policy['models'][key]['scope'] == group['scope']]
    observe = hs_policy['kind'] in ('fixed', 'probe') or (hs_policy['kind'] == 'learned' and bool(applicable_models))
    if observe:
        state = robo.state(arm=args.get('arm', 0))
        scale = max(1e-06, state.world_scale)
        tip = state.tip_pos
        holding = float(state.holding)
        arms = robo.n_arms / 2.0
        observed_step = state.step
        target = args.get('xyz', args.get('xyz0'))
        target_distance = 0.0
        target_height = 0.0
        if target is not None:
            target_distance = min(10.0, float(np.linalg.norm(np.asarray(target) - np.asarray(tip))) / (0.01 * scale))
            target_height = max(-10.0, min(10.0, (target[2] - tip[2]) / (0.01 * scale)))
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        features = [holding, max(0.0, min(1.0, state.steps_left / 50)), min(10.0, max(0.0, goal / (0.01 * scale))), target_distance, target_height, float(args.get('gripper', args.get('gripper0', 1)) < 0), float(bool(args.get('close', False))), arms, float(method in ('move_to', 'move_to_both', 'home')), float(method == 'set_gripper'), float(method == 'move_to_both'), min(1.0, group['action_count'] / 8.0), float(group['has_grip']), float(group['has_both']), 0.0, min(1.0, max(0.0, args.get('max_steps', args.get('steps', 0)) / 50))]
        if hs_policy['kind'] == 'fixed' or (hs_policy['kind'] == 'probe' and index == hs_policy['index']):
            selected = hs_policy['version']
        elif hs_policy['kind'] == 'learned':
            best = hs_policy['threshold']
            for version in sorted(hs_policy['models']):
                model = hs_policy['models'][version]
                supported = model['scope'] == group['scope'] and all([model['lower'][i] - model['margins'][i] <= features[i] <= model['upper'][i] + model['margins'][i] for i in range(16)])
                if supported:
                    value = model['coefficients'][0] + sum([model['coefficients'][i + 1] * features[i] for i in range(16)])
                    if value > best:
                        selected = version
                        best = value
    if hs_version_scopes.get(selected) != group['scope']:
        selected = 'original'
    context['features'] = features
    context['version'] = selected
    print('GROUP_ENTRY ' + json.dumps({'index': index, 'group': group, 'features': features, 'version': selected, 'step': observed_step}, sort_keys=True))
    return selected

def hs_native_move_to(values):
    return robo.move_to(xyz=values['xyz'], gripper=values['gripper'], arm=values['arm'], target_yaw=values['target_yaw'], target_pitch=values['target_pitch'], tol=values['tol'], step_clip=values['step_clip'], max_steps=values['max_steps'])

def hs_call_move_to(context, arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    args = {'xyz': arg0, 'gripper': arg1, 'arm': arg2, 'target_yaw': arg3, 'target_pitch': arg4, 'tol': arg5, 'step_clip': arg6, 'max_steps': arg7}
    selected = hs_choose(context, 'move_to', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 's2r2_nearest_declared_yaw' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 's2r2_fixture_contact_closure_recovery' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_1_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': False}, sort_keys=True))
    return hs_native_move_to(args)

def hs_native_move_to_both(values):
    return robo.move_to_both(xyz0=values['xyz0'], gripper0=values['gripper0'], xyz1=values['xyz1'], gripper1=values['gripper1'], target_angle0=values['target_angle0'], target_angle1=values['target_angle1'], tol=values['tol'], step_clip=values['step_clip'], max_steps=values['max_steps'])

def hs_call_move_to_both(context, arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7, arg8):
    args = {'xyz0': arg0, 'gripper0': arg1, 'xyz1': arg2, 'gripper1': arg3, 'target_angle0': arg4, 'target_angle1': arg5, 'tol': arg6, 'step_clip': arg7, 'max_steps': arg8}
    selected = hs_choose(context, 'move_to_both', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': False}, sort_keys=True))
    return hs_native_move_to_both(args)

def hs_native_set_gripper(values):
    return robo.set_gripper(close=values['close'], arm=values['arm'], steps=values['steps'])

def hs_call_set_gripper(context, arg0, arg1, arg2):
    args = {'close': arg0, 'arm': arg1, 'steps': arg2}
    selected = hs_choose(context, 'set_gripper', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 's2r2_fixture_contact_closure_recovery' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_1_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)