def hs_guard_0_move_to(method, args, memory, features, group):
    return group['has_grip'] and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    a = args.get('arm', 0)
    s = robo.state(arm=a)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    local_contact = False
    if args['gripper'] > 0 and (not s.holding) and (g is not None):
        local_contact = float(np.linalg.norm(np.array(args['xyz']) - np.array(g))) <= 0.6 * u and s.tip_pos[2] >= g[2] - 0.1 * u
    if local_contact:
        values['xyz'] = list(g)
        tol = args.get('tol')
        values['tol'] = min(tol, 0.02 * u) if tol is not None else 0.02 * u
        yaw = args.get('target_yaw')
        if yaw is not None:
            delta = (yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
            values['target_yaw'] = s.tip_euler[2] + delta
        if s.steps_left >= 18:
            values['max_steps'] = min(s.steps_left - 10, max(6, args.get('max_steps', 40)))
    result = original(values)
    if local_contact:
        memory['arrival_arm'] = a
        memory['arrival_reached'] = result.reached
        if result.rot_kind == 'yaw' and (not result.terminated) and (not result.truncated) and (args.get('target_yaw') is None) and (args.get('target_pitch') is None) and (not memory.get(('yaw_attempted', a), False)):
            q = robo.state(arm=a)
            if q.grasp_point is not None and q.object_yaw is not None and (not q.holding) and (q.steps_left >= 14):
                delta = (q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                gap = float(np.linalg.norm(np.array(q.grasp_point) - np.array(q.tip_pos)))
                if abs(delta) > 0.08 and gap <= 0.5 * u:
                    memory['yaw_attempted', a] = True
                    result = robo.move_to(list(q.grasp_point), gripper=1.0, arm=a, target_yaw=q.tip_euler[2] + delta, tol=0.02 * u, step_clip=0.3 * u, max_steps=min(4, q.steps_left - 10))
                    memory['arrival_reached'] = result.reached
    return result
    return original(values)

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group['has_grip'] and True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    safe = True
    long_travel = False
    unit = 0.01 * robo.world_scale
    s = robo.state(arm=args.get('arm', 0))
    target = np.array(args['xyz'], dtype=float)
    safe = args['gripper'] > 0 and (not s.holding)
    if s.grasp_point is not None:
        safe = safe and min(target[2], s.tip_pos[2]) >= s.grasp_point[2] + unit
    long_travel = float(np.linalg.norm(target - np.array(s.tip_pos))) > 1.5 * unit
    if safe and args.get('target_yaw') is not None:
        delta = (args['target_yaw'] - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
        values['target_yaw'] = s.tip_euler[2] + delta
    if safe and long_travel:
        values['step_clip'] = unit
        tol = args.get('tol')
        values['tol'] = max(tol, 0.04 * unit) if tol is not None else 0.04 * unit
    result = original(values)
    return result

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group['has_grip'] and False

def hs_version_0_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    a = args.get('arm', 0)
    return original(values)

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return not group['has_grip'] and True

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    safe = True
    long_travel = False
    unit = 0.01 * robo.world_scale
    s0 = robo.state(arm=0)
    s1 = robo.state(arm=1)
    t0 = np.array(args['xyz0'], dtype=float)
    t1 = np.array(args['xyz1'], dtype=float)
    safe = args['gripper0'] > 0 and args['gripper1'] > 0 and (not s0.holding) and (not s1.holding)
    if s0.grasp_point is not None:
        safe = safe and min(t0[2], s0.tip_pos[2]) >= s0.grasp_point[2] + unit
    if s1.grasp_point is not None:
        safe = safe and min(t1[2], s1.tip_pos[2]) >= s1.grasp_point[2] + unit
    long_travel = max(float(np.linalg.norm(t0 - np.array(s0.tip_pos))), float(np.linalg.norm(t1 - np.array(s1.tip_pos)))) > 1.5 * unit
    if safe and long_travel:
        values['step_clip'] = unit
        tol = args.get('tol')
        values['tol'] = max(tol, 0.04 * unit) if tol is not None else 0.04 * unit
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group['has_grip'] and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    a = args.get('arm', 0)
    if args.get('close', True) and memory.get('arrival_arm') == a and memory.get('arrival_reached', False):
        s = robo.state(arm=a)
        values['steps'] = min(s.steps_left, max(4, args.get('steps', 4)))
    result = original(values)
    if not args.get('close', True) and memory.get('arrival_arm') == a:
        memory['arrival_reached'] = False
    return result
    return original(values)

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return not group['has_grip'] and False

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    safe = True
    long_travel = False
    unit = 0.01 * robo.world_scale
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'high_clearance_parallel_speed_v3': {'scope': 'psm', 'coefficients': [-0.2624753748753278, 0.07078554473768069, -0.11796350263449767, -0.007563818488380884, 0.01896795990969153, -0.04296376297278082, 0.13780549128342326, 0.0, 0.051050283533356014, -2.624753741365279e-07, 0.0, 0.0689050294425952, -3.280942176275845e-08, 0.0, 0.0689050294425952, 0.0, -0.012351033792887857], 'lower': [0.0, 0.28, 1.0662, 1.0966004741928563, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.14], 'upper': [1.0, 1.0, 9.072, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.125, 0.0, 1.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 22, 'scene_clusters': 12}, 'observed_channel_contact_v3': {'scope': 'psm', 'coefficients': [-0.004013318884413057, -0.00032074774918092506, -0.003273486656121847, -0.000723795959349431, -0.004551296249584227, 0.004390623721544919, 0.0, 0.0, -0.0015495341100506595, -0.004758536015498239, 0.004758532002179358, 0.0, -0.0013082469557211633, -4.0133188869768105e-09, 0.0, 0.0, -0.00020210692263647145], 'lower': [0.0, 0.2, 2.6376, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.9, 9.0722, 2.5096438153650404, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 16, 'scene_clusters': 10}}, 'threshold': 0.0}
hs_version_scopes = {'observed_channel_contact_v3': 'psm', 'high_clearance_parallel_speed_v3': 'psm'}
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
    if selected == 'observed_channel_contact_v3' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'high_clearance_parallel_speed_v3' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'observed_channel_contact_v3' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both'}, sort_keys=True))
        return result
    if selected == 'high_clearance_parallel_speed_v3' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_1_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': False}, sort_keys=True))
    return hs_native_move_to_both(args)

def hs_native_set_gripper(values):
    return robo.set_gripper(close=values['close'], arm=values['arm'], steps=values['steps'])

def hs_call_set_gripper(context, arg0, arg1, arg2):
    args = {'close': arg0, 'arm': arg1, 'steps': arg2}
    selected = hs_choose(context, 'set_gripper', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 'observed_channel_contact_v3' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'high_clearance_parallel_speed_v3' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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