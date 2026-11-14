def hs_guard_0_move_to(method, args, memory, features, group):
    return features['arm_count'] == 0.5 and (not features['holding']) and (args['gripper'] > 0) and (args.get('target_yaw') != None)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    requested = float(args['target_yaw'])
    arm = args.get('arm', 0)
    cached = False
    if memory.get('yaw_arm') == arm and memory.get('yaw_requested') is not None:
        difference = (requested - memory['yaw_requested'] + math.pi / 2) % math.pi - math.pi / 2
        cached = abs(difference) < 1e-06
    if cached:
        values['target_yaw'] = memory['yaw_command']
    else:
        s = robo.state(arm=arm)
        if not s.holding:
            difference = (requested - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
            values['target_yaw'] = s.tip_euler[2] + difference
            memory['yaw_arm'] = arm
            memory['yaw_requested'] = requested
            memory['yaw_command'] = values['target_yaw']
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return features['arm_count'] > 0.5 and args['gripper'] > 0 and group['has_grip']

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if s.n_arms == 2 and (not s.holding) and (s.grasp_point is not None):
        donor = robo.state(arm=1 - arm)
        if donor.holding:
            u = 0.01 * s.world_scale
            g = s.grasp_point
            p = args['xyz']
            dx = p[0] - g[0]
            dy = p[1] - g[1]
            dz = p[2] - g[2]
            near = dx * dx + dy * dy <= u * u and -0.25 * u <= dz <= 2.0 * u
            follows_hover = False
            if memory.get('receiver_arm') == arm and memory.get('receiver_hover', False):
                previous = memory['receiver_source']
                hx = p[0] - previous[0]
                hy = p[1] - previous[1]
                follows_hover = hx * hx + hy * hy <= (0.25 * u) ** 2 and p[2] < previous[2] - 0.05 * u
            if near:
                descending = abs(dz) <= 0.1 * u or follows_hover
                offset = 0.0
                if args.get('target_pitch') is not None:
                    offset = 0.0008 * s.world_scale
                z = p[2]
                if descending:
                    z = g[2]
                values['xyz'] = [g[0] + offset, g[1], z]
                memory['receiver_arm'] = arm
                memory['receiver_source'] = [p[0], p[1], p[2]]
                memory['receiver_hover'] = not descending
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'live_receiver_descent_v1': {'scope': 'psm', 'coefficients': [-0.718057548755035, 0.06246129304802971, -0.03485315042324613, -0.0029127303467680844, 0.1271932540152585, 0.11383278035870421, 0.0, 0.0, 0.1048312382186042, -0.062462011105578245, 0.06246129304802973, 0.0, 0.028540779914732334, -7.180575491773292e-07, 0.0, 0.0, -0.02529088349236112], 'lower': [0.0, 0.52, 3.2358, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.25, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.9, 9.0722, 2.5000042319964177, 0.00020000000000131024, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 10, 'scene_clusters': 6}, 'single_arm_symmetric_alignment_v1': {'scope': 'psm', 'coefficients': [-0.8673007722340528, -0.2208055545239089, -0.07340585875338886, -0.024196737544545304, 0.03193704519526957, 0.018109643018177857, 0.10812459171390096, 0.0, 0.13446348750318265, -8.673007717670763e-07, 0.0, 0.0, 0.05747429940830964, 0.22989763128362417, 0.0, 0.0, -0.03114058589465791], 'lower': [0.0, 0.34, 2.2853999999999997, 0.11805812127931516, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 7.85915726779914, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'single_arm_symmetric_alignment_v1': 'psm', 'live_receiver_descent_v1': 'psm'}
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
    if selected == 'single_arm_symmetric_alignment_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'live_receiver_descent_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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