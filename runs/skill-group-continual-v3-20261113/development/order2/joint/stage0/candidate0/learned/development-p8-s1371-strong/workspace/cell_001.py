def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    yaw_known = args.get('target_yaw') is not None or (memory.get('mode') == 'yaw' and memory.get('approach_arm') == arm)
    if args['gripper'] >= 0 and args.get('target_pitch') is None and yaw_known:
        s = robo.state(arm)
        u = 0.01 * s.world_scale
        if s.n_arms == 2 and (not s.holding) and (s.grasp_point is not None):
            donor = robo.state(1 - arm)
            g = np.array(s.grasp_point)
            target = np.array(args['xyz'], dtype=float)
            if donor.holding and np.linalg.norm(target[:2] - g[:2]) <= 0.75 * u and (target[2] >= g[2] - 0.2 * u):
                target[0] = g[0]
                target[1] = g[1]
                if target[2] <= g[2] + 0.5 * u:
                    target[2] = g[2]
                    clip = args.get('step_clip')
                    values['step_clip'] = min(clip if clip is not None else 0.4 * u, 0.4 * u)
                    if s.steps_left >= 15:
                        values['max_steps'] = min(max(args.get('max_steps', 40), 5), s.steps_left - 10)
                if s.object_yaw is not None:
                    yaw = s.object_yaw
                    values['target_yaw'] = yaw + math.pi * math.floor((s.tip_euler[2] - yaw) / math.pi + 0.5)
                values['xyz'] = target.tolist()
    result = original(values)
    memory['mode'] = result.rot_kind
    memory['approach_arm'] = arm
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group.get('has_grip', False) and True and (args.get('gripper', 1) < 0)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(args.get('arm', 0))
    u = 0.01 * s.world_scale
    if s.n_arms == 2 and s.holding and (s.object_pos is not None) and (s.place_point is not None):
        target = np.array(args['xyz'], dtype=float)
        place = np.array(s.place_point)
        goal = np.array(s.desired_goal)
        tip = np.array(s.tip_pos)
        base = np.array(s.object_pos)
        fixture = np.linalg.norm(place[:2] - goal[:2]) > 0.02 * u
        directed = np.linalg.norm(target[:2] - place[:2]) <= 0.5 * u
        lateral = np.linalg.norm(target[:2] - tip[:2]) > 0.5 * u
        if fixture and directed and lateral:
            target[0] = goal[0] + tip[0] - base[0]
            target[1] = goal[1] + tip[1] - base[1]
            values['xyz'] = target.tolist()
            clip = args.get('step_clip')
            values['step_clip'] = min(clip if clip is not None else 0.4 * u, 0.7 * u)
    result = original(values)
    return result

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    result = original(values)
    return result

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return not group.get('has_grip', False) and False and (args.get('gripper', 1) < 0)

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(args.get('arm', 0))
    u = 0.01 * s.world_scale
    if s.n_arms == 2 and s.holding and (s.object_pos is not None) and (s.place_point is not None):
        target = np.array(args['xyz'], dtype=float)
        place = np.array(s.place_point)
        goal = np.array(s.desired_goal)
        tip = np.array(s.tip_pos)
        base = np.array(s.object_pos)
        fixture = np.linalg.norm(place[:2] - goal[:2]) > 0.02 * u
        directed = np.linalg.norm(target[:2] - place[:2]) <= 0.5 * u
        lateral = np.linalg.norm(target[:2] - tip[:2]) > 0.5 * u
        if fixture and directed and lateral:
            target[0] = goal[0] + tip[0] - base[0]
            target[1] = goal[1] + tip[1] - base[1]
            values['xyz'] = target.tolist()
            clip = args.get('step_clip')
            values['step_clip'] = min(clip if clip is not None else 0.4 * u, 0.7 * u)
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    if args.get('close', True) and memory.get('mode') == 'yaw' and (memory.get('approach_arm') == args.get('arm', 0)):
        s = robo.state(args.get('arm', 0))
        if not s.holding and s.steps_left >= 12:
            values['steps'] = max(args.get('steps', 4), 4)
    result = original(values)
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return not group.get('has_grip', False) and False and (args.get('gripper', 1) < 0)

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(args.get('arm', 0))
    u = 0.01 * s.world_scale
    if s.n_arms == 2 and s.holding and (s.object_pos is not None) and (s.place_point is not None):
        target = np.array(args['xyz'], dtype=float)
        place = np.array(s.place_point)
        goal = np.array(s.desired_goal)
        tip = np.array(s.tip_pos)
        base = np.array(s.object_pos)
        fixture = np.linalg.norm(place[:2] - goal[:2]) > 0.02 * u
        directed = np.linalg.norm(target[:2] - place[:2]) <= 0.5 * u
        lateral = np.linalg.norm(target[:2] - tip[:2]) > 0.5 * u
        if fixture and directed and lateral:
            target[0] = goal[0] + tip[0] - base[0]
            target[1] = goal[1] + tip[1] - base[1]
            values['xyz'] = target.tolist()
            clip = args.get('step_clip')
            values['step_clip'] = min(clip if clip is not None else 0.4 * u, 0.7 * u)
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'live_base_delivery_v1': {'scope': 'psm', 'coefficients': [-0.24841564914219844, -0.12493919755029435, 0.0025147048482593998, 0.058012766745934904, -0.008012557122805393, 0.2648997788095628, -0.07865704843266916, 0.0, -2.484156494100148e-07, -2.4841564940952904e-07, 0.0, 0.0, -3.105195617640722e-08, 0.0, 0.0, 0.0, -0.01988551379809352], 'lower': [0.0, 0.34, 3.2019999999999995, 0.7028000284575976, -0.9314, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.12], 'upper': [1.0, 0.68, 9.448599999999999, 5.013555804017742, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}, 'yaw_contact_chain_v1': {'scope': 'psm', 'coefficients': [0.00241954711947185, -0.0001975474849080503, -0.00029432403065794444, -0.0007574164927665576, -0.0024011329670121334, 0.002637735641912664, 0.0, 0.0, 2.4195471210759465e-09, -0.00037704973128922103, 0.0003770521508363438, 0.0, -9.42621303789154e-05, 2.4195471209583297e-09, 0.0, 0.0, -6.01999938570404e-05], 'lower': [0.0, 0.2, 2.6376, 0.0, -1.9998000000000005, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.9, 9.0722, 1.9998084108233973, 0.388200000000003, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.12], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'yaw_contact_chain_v1': 'psm', 'live_base_delivery_v1': 'psm'}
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
    if selected == 'yaw_contact_chain_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'live_base_delivery_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'yaw_contact_chain_v1' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both'}, sort_keys=True))
        return result
    if selected == 'live_base_delivery_v1' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'yaw_contact_chain_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'live_base_delivery_v1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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