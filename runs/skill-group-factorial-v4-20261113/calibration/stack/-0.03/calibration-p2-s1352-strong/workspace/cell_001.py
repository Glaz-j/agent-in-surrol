def hs_guard_0_move_to(method, args, memory, features, group):
    return 'move_to' in group['methods'] and args.get('gripper', 1) < 0

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    p = s.place_point
    target = np.array(args['xyz'], dtype=float)
    if s.holding and p is not None and (s.steps_left > 6):
        fixture = np.linalg.norm(np.array(p[:2]) - np.array(s.desired_goal[:2])) > 0.02 * u
        destination = np.linalg.norm(target[:2] - np.array(p[:2])) <= 0.3 * u
        if fixture and destination and (target[2] >= p[2] + u):
            clip = args.get('step_clip')
            if clip is None:
                clip = 0.4 * u
            distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
            needed = int(math.ceil(distance / clip)) + 2
            values['max_steps'] = min(s.steps_left - 6, max(args.get('max_steps', 40), needed))
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return 'move_to' in group['methods'] and group['has_grip'] and True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    phase = ''
    reserve = 12
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    target = np.array(args['xyz'], dtype=float)
    if args['gripper'] >= 0 and (not s.holding) and (s.grasp_point is not None):
        g = np.array(s.grasp_point)
        near = np.linalg.norm(target[:2] - g[:2]) <= 0.75 * u
        if s.n_arms == 2 and near and (target[2] >= g[2] - 0.2 * u):
            donor = robo.state(arm=1 - arm)
            if donor.holding:
                reserve = 16
                if target[2] > g[2] + 0.5 * u:
                    target[:2] = g[:2]
                    values['xyz'] = target.tolist()
                    memory['hover_arm'] = arm
                    phase = 'hover'
                elif abs(target[2] - g[2]) <= 0.2 * u:
                    aligned = np.linalg.norm(np.array(s.tip_pos[:2]) - g[:2]) <= 0.2 * u
                    above = s.tip_pos[2] >= g[2] - 0.02 * u
                    hover_ok = memory.get('hover_arm') != arm or memory.get('hover_reached', False)
                    if aligned and above and hover_ok:
                        target = g.copy()
                        values['xyz'] = target.tolist()
        if phase != 'hover' and np.linalg.norm(target - g) <= 0.2 * u:
            memory['anchor'] = target.tolist()
            memory['arm'] = arm
            memory['closed'] = False
            phase = 'approach'
    elif args['gripper'] < 0 and memory.get('closed', False) and (memory.get('arm') == arm):
        anchor = memory['anchor']
        if np.linalg.norm(target[:2] - np.array(anchor[:2])) <= 0.2 * u and target[2] > anchor[2] + u:
            phase = 'lift'
            memory['closed'] = False
    if phase and s.steps_left > reserve:
        clip = args.get('step_clip')
        if clip is None:
            clip = 0.4 * u
        distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
        needed = int(math.ceil(distance / clip)) + 1
        if needed > args.get('max_steps', 40):
            values['max_steps'] = max(args.get('max_steps', 40), min(needed, s.steps_left - reserve))
    result = original(values)
    if phase == 'hover':
        memory['hover_reached'] = result.reached
    if phase == 'approach':
        memory['arrived'] = result.reached
    return result

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return 'move_to' in group['methods'] and False

def hs_version_0_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    result = original(values)
    return result

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return 'move_to' in group['methods'] and group['has_grip'] and False

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    phase = ''
    reserve = 12
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return 'move_to' in group['methods'] and False

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    result = original(values)
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return 'move_to' in group['methods'] and group['has_grip'] and True

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    phase = ''
    reserve = 12
    result = original(values)
    if memory.get('arm') == args.get('arm', 0):
        memory['closed'] = bool(args['close'] and memory.get('arrived', False))
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'fixture_delivery_budget_v1': {'scope': 'psm', 'coefficients': [0.18448567143876504, -0.05744845860553446, -0.0200257381320378, 0.0024743927501537826, -0.014157671098185018, 0.1338407249457328, -0.05744845860553447, 0.0, 0.030984769774144345, 1.8448567140647907e-07, 0.0, 0.0, 0.015492361826363257, 0.06196935506261742, 0.0, 0.0, -0.00707734296665314], 'lower': [0.0, 0.28, 1.8401999999999998, 0.6082000000000054, -1.6008000000000067, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.04], 'upper': [1.0, 1.0, 9.5338, 8.21549270342321, 0.7858000000000054, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.26], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 24, 'scene_clusters': 6}, 'live_receiver_grasp_budget_v2': {'scope': 'psm', 'coefficients': [-0.026549814323374672, 0.0, -0.0011216493633160927, -0.0001592468209293857, 0.0025769153351472944, -0.0007151249323883975, 0.0, 0.0, -0.0018258544910359155, -2.6549814326903263e-08, 0.0, 0.0, -9.956180372015752e-09, -2.6549814326833744e-08, 0.0, 0.0, 0.000358886970708884], 'lower': [0.0, 0.28, 3.7712, 0.6082000000000054, -2.5, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.04], 'upper': [0.0, 0.9, 9.5338, 2.5630755041551225, 0.7858000000000054, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 16, 'scene_clusters': 6}}, 'threshold': -0.03}
hs_version_scopes = {'fixture_delivery_budget_v1': 'psm', 'live_receiver_grasp_budget_v2': 'psm'}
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
    if selected == 'fixture_delivery_budget_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'live_receiver_grasp_budget_v2' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'fixture_delivery_budget_v1' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both'}, sort_keys=True))
        return result
    if selected == 'live_receiver_grasp_budget_v2' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'fixture_delivery_budget_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'live_receiver_grasp_budget_v2' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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