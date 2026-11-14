def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('gripper', 1) < 0 and features[0] > 0.5 and (abs(features[4]) <= 0.5) and (features[1] > 0.12)

def hs_version_0_move_to(method, args, memory, features, group, original):
    result = original(args)
    if not result.terminated and (not result.truncated) and (not result.reached) and result.angle_reached:
        s = robo.state(arm=args.get('arm', 0))
        u = 0.01 * s.world_scale
        p = s.place_point
        target = np.array(args['xyz'], dtype=float)
        if s.holding and p is not None and (s.steps_left > 6):
            fixture = np.linalg.norm(np.array(p[:2]) - np.array(s.desired_goal[:2])) > 0.02 * u
            destination = np.linalg.norm(target[:2] - np.array(p[:2])) <= 0.3 * u
            distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
            progress = float(np.linalg.norm(target - np.array(result.start_xyz))) - result.final_dist
            if fixture and destination and (target[2] >= p[2] + u) and (distance <= 2 * u) and (progress > 0.1 * u):
                clip = args.get('step_clip')
                if clip is None:
                    clip = 0.4 * u
                values = dict(args)
                values['max_steps'] = min(4, s.steps_left - 6, int(math.ceil(distance / clip)) + 1)
                result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) >= 0 and features[0] < 0.5 and (features[4] < -0.02) and (features[3] * features[3] - features[4] * features[4] <= 0.04) and (features[1] > 0.24)

def hs_version_1_move_to(method, args, memory, features, group, original):
    result = original(args)
    if not result.terminated and (not result.truncated) and (not result.reached) and result.angle_reached and (result.steps_used >= args.get('max_steps', 40)):
        s = robo.state(arm=args.get('arm', 0))
        u = 0.01 * s.world_scale
        target = np.array(args['xyz'], dtype=float)
        clip = args.get('step_clip')
        if clip is None:
            clip = 0.4 * u
        if not s.holding and s.grasp_point is not None and (s.steps_left >= 14):
            local = np.linalg.norm(target - np.array(s.grasp_point)) <= 0.2 * u
            vertical = np.linalg.norm(target[:2] - np.array(s.tip_pos[:2])) <= 0.2 * u
            distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
            progress = float(np.linalg.norm(target - np.array(result.start_xyz))) - result.final_dist
            if local and vertical and (s.tip_pos[2] > target[2]) and (distance <= 2 * clip) and (progress > 0.1 * u):
                values = dict(args)
                values['max_steps'] = 2
                result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'atomic_descent_residual_v3': {'scope': 'psm', 'coefficients': [-0.0024151639526113016, 0.00022816300542756118, -0.00025482399064742693, -0.0008867286366275126, 0.001386521476333922, 0.0011902353994274048, 0.0005765315136141007, 0.0, -0.0005527950553839412, -2.415163950916366e-09, 0.0, 0.0, -3.0189549386565636e-10, 0.0, 0.0, 0.0, 7.609311211210838e-05], 'lower': [0.0, 0.26, 1.8401999999999998, 1.5996172167115468, -1.6008000000000067, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.1], 'upper': [1.0, 1.0, 9.5338, 8.21549270342321, 0.5069999999999997, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.26], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 24, 'scene_clusters': 6}, 'fixture_residual_completion_v2': {'scope': 'psm', 'coefficients': [-0.11945257317780678, 0.10093418794993557, -0.009473970780271176, -0.0021541131529271332, 0.01573540129758713, 0.017482400741365343, 0.029536528850120397, 0.0, 0.1546617163951885, -1.1945257317067713e-07, 0.0, 0.0, -1.4931571646074503e-08, 0.0, 0.0, 0.0, -0.017821449135677337], 'lower': [0.0, 0.26, 1.8401999999999998, 1.5996172167115468, -1.6008000000000067, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.1], 'upper': [1.0, 1.0, 9.5338, 8.21549270342321, 0.5069999999999997, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.26], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 24, 'scene_clusters': 6}}, 'threshold': -0.03}
hs_version_scopes = {'fixture_residual_completion_v2': 'psm', 'atomic_descent_residual_v3': 'psm'}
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
    if selected == 'fixture_residual_completion_v2' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'atomic_descent_residual_v3' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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