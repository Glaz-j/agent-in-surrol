def hs_guard_0_move_to(method, args, memory, features, group):
    return args['gripper'] > 0 and args.get('target_yaw') is not None and (args.get('target_pitch') is None)

def hs_version_0_move_to(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1 or s.holding or s.grasp_point is None or (s.object_yaw is None):
        return original(args)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    target = args['xyz']
    if abs(target[0] - g[0]) > 0.5 * u or abs(target[1] - g[1]) > 0.5 * u or (not -0.2 * u <= target[2] - g[2] <= 3 * u):
        return original(args)
    yaw = s.object_yaw
    best = yaw
    error = abs(math.atan2(math.sin(yaw - s.tip_euler[2]), math.cos(yaw - s.tip_euler[2])))
    for candidate in [yaw - math.pi, yaw + math.pi]:
        candidate_error = abs(math.atan2(math.sin(candidate - s.tip_euler[2]), math.cos(candidate - s.tip_euler[2])))
        if candidate_error < error:
            best = candidate
            error = candidate_error
    values = dict(args)
    values['target_yaw'] = best
    return original(values)

def hs_guard_1_move_to(method, args, memory, features, group):
    return args['gripper'] > 0 or False

def hs_version_1_move_to(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1 or s.holding or s.grasp_point is None:
        return original(args)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    values = dict(args)
    target = args['xyz']
    near = abs(target[0] - g[0]) <= 0.5 * u and abs(target[1] - g[1]) <= 0.5 * u and (abs(target[2] - g[2]) <= 0.25 * u)
    if near:
        values['xyz'] = list(g)
        values['tol'] = min(args['tol'], 0.02 * u) if args.get('tol') is not None else 0.02 * u
        clip = args.get('step_clip')
        if clip is None or 0.3 * u <= clip <= 0.4 * u:
            values['step_clip'] = 0.4 * u
        if args.get('target_yaw') is not None and args.get('target_pitch') is None and (s.object_yaw is not None):
            values['target_yaw'] = s.object_yaw
    return original(values)
    if False:
        distance = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return args['close']

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1 or s.holding or s.grasp_point is None:
        return original(args)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    values = dict(args)
    distance = float(np.linalg.norm(np.array(s.tip_pos) - np.array(g)))
    if distance <= 0.25 * u and 3 <= args['steps'] < 5 and (s.steps_left >= 20):
        values['steps'] = 5
    return original(values)
    if False:
        clip = None
        near = None
        target = None
import json
hs_policy = {'kind': 'probe', 'index': 11, 'version': 's2_local_descent_dwell'}
hs_version_scopes = {'s2_local_yaw_refresh': 'psm', 's2_local_descent_dwell': 'psm'}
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
    if selected == 's2_local_yaw_refresh' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 's2_local_descent_dwell' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 's2_local_descent_dwell' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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