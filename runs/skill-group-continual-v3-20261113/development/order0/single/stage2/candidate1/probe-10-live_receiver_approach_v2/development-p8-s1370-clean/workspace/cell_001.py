def hs_guard_0_move_to(method, args, memory, features, group):
    return True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    t = args['xyz']
    distance = float(np.linalg.norm(np.array(t) - np.array(s.tip_pos)))
    clear = s.grasp_point is None or t[2] >= s.grasp_point[2] + 0.8 * u
    if args['gripper'] > 0 and (not s.holding) and clear and (distance > 2.0 * u):
        values['step_clip'] = u
        if args.get('target_yaw') is not None and args.get('target_pitch') is None:
            error = (args['target_yaw'] - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
            values['target_yaw'] = s.tip_euler[2] + error
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args['gripper'] > 0 and features['arm_count'] > 0.5 and (not features['holding'])

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if s.n_arms != 2 or s.holding or s.grasp_point is None:
        result = original(values)
        return result
    donor = robo.state(arm=1 - arm)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    t = args['xyz']
    endpoint_near = math.hypot(t[0] - g[0], t[1] - g[1]) <= 0.6 * u and abs(t[2] - g[2]) <= 0.35 * u
    if not donor.holding or not endpoint_near:
        result = original(values)
        return result
    lateral = math.hypot(s.tip_pos[0] - g[0], s.tip_pos[1] - g[1])
    if lateral > 0.5 * u and s.steps_left >= 12:
        values['xyz'] = [g[0], g[1], max(s.tip_pos[2], g[2] + 0.8 * u)]
        values['max_steps'] = min(args['max_steps'], 4)
        result = original(values)
        if result.terminated or result.truncated or (not result.reached):
            return result
        s = robo.state(arm=arm)
        donor = robo.state(arm=1 - arm)
        if not donor.holding or s.grasp_point is None:
            return result
        g = s.grasp_point
        values = dict(args)
    elif lateral > 0.5 * u:
        result = original(values)
        return result
    values['xyz'] = list(g)
    values['tol'] = min(args.get('tol') or 0.02 * u, 0.02 * u)
    values['step_clip'] = min(args.get('step_clip') or 0.4 * u, 0.4 * u)
    result = original(values)
    return result

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return True

def hs_version_0_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    s0 = robo.state(arm=0)
    s1 = robo.state(arm=1)
    u = 0.01 * s0.world_scale
    t0 = args['xyz0']
    t1 = args['xyz1']
    clear0 = s0.grasp_point is None or t0[2] >= s0.grasp_point[2] + 0.8 * u
    clear1 = s1.grasp_point is None or t1[2] >= s1.grasp_point[2] + 0.8 * u
    d0 = float(np.linalg.norm(np.array(t0) - np.array(s0.tip_pos)))
    d1 = float(np.linalg.norm(np.array(t1) - np.array(s1.tip_pos)))
    if args['gripper0'] > 0 and args['gripper1'] > 0 and (not s0.holding) and (not s1.holding) and clear0 and clear1 and (max(d0, d1) > 2.0 * u):
        values['step_clip'] = u
    result = original(values)
    return result
import json
hs_policy = {'kind': 'probe', 'index': 10, 'version': 'live_receiver_approach_v2'}
hs_version_scopes = {'empty_traverse_pacing_v2': 'psm', 'live_receiver_approach_v2': 'psm'}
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
    if selected == 'empty_traverse_pacing_v2' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'live_receiver_approach_v2' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'empty_traverse_pacing_v2' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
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
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)