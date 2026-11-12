def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) >= 0

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    if args.get('target_pitch') != None:
        result = original(values)
        return result
    s = robo.state(arm=args.get('arm', 0))
    if s.holding:
        result = original(values)
        return result
    u = 0.01 * s.world_scale
    g = s.grasp_point
    near = False
    if g != None:
        t = args['xyz']
        near = abs(t[2] - g[2]) <= 0.4 * u and np.linalg.norm(np.array(t[:2]) - np.array(g[:2])) <= u
    if args.get('target_yaw') != None:
        values['target_yaw'] = s.tip_euler[2] + (args['target_yaw'] - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    if not near:
        result = original(values)
        return result
    values['xyz'] = list(g)
    values['tol'] = min(args.get('tol') or 0.02 * u, 0.02 * u)
    values['step_clip'] = min(args.get('step_clip') or 0.4 * u, 0.4 * u)
    budget = args.get('max_steps', 40)
    if args.get('target_yaw') != None or budget <= 1:
        result = original(values)
        return result
    values['max_steps'] = 1
    result = original(values)
    if result.terminated or result.truncated:
        return result
    q = robo.state(arm=args.get('arm', 0))
    left = budget - result.steps_used
    if result.rot_kind == 'yaw' and q.object_yaw != None:
        values['target_yaw'] = q.tip_euler[2] + (q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
        if q.grasp_point != None:
            values['xyz'] = list(q.grasp_point)
        if q.steps_left >= 12:
            left += 3
    if left <= 0 or q.steps_left <= 0:
        return result
    values['max_steps'] = min(left, q.steps_left)
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', 1) < 0

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    p = s.place_point
    t = args['xyz']
    if s.holding and p != None:
        fixture = np.linalg.norm(np.array(p[:2]) - np.array(s.desired_goal[:2])) > 0.02 * u
        delivery = np.linalg.norm(np.array(t[:2]) - np.array(p[:2])) <= u
        horizontal = abs(t[2] - s.tip_pos[2]) <= 0.5 * u
        if fixture and delivery and horizontal:
            values['xyz'] = [p[0], p[1], t[2]]
            values['step_clip'] = min(args.get('step_clip') or 0.4 * u, 0.7 * u)
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'local_channel_descent_v3': {'scope': 'psm', 'coefficients': [-0.07559753272441529, 0.024020048330326685, -0.06135043421356374, -0.014384869753400729, 0.00925086136007324, -0.02485343487484747, 0.04978751116097875, 0.0, 0.07243014535376932, -7.559753279231612e-08, 0.0, 0.0, -9.44969159908103e-09, 0.0, 0.0, 0.0, -0.025566171130072528], 'lower': [0.0, 0.28, 1.0662, 0.11805812127931516, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 22, 'scene_clusters': 12}, 'local_live_fixture_carry_v3': {'scope': 'psm', 'coefficients': [-0.002036150408325868, -0.0026680940696051677, 0.0026399875975599263, -0.0002609786493650172, -0.00013844109236961613, -0.00047019991922904166, -0.004851241248013674, 0.0, 6.737759194692557e-05, -2.0361504076265237e-09, 0.0, 0.0, -2.545188009532398e-10, 0.0, 0.0, 0.0, 4.659454481758441e-05], 'lower': [0.0, 0.28, 1.0662, 0.11805812127931516, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 22, 'scene_clusters': 12}}, 'threshold': 0.0}
hs_version_scopes = {'local_channel_descent_v3': 'psm', 'local_live_fixture_carry_v3': 'psm'}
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
    if selected == 'local_channel_descent_v3' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'local_live_fixture_carry_v3' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)