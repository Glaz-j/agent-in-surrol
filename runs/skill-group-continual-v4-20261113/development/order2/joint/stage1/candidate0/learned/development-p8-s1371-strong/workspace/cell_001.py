def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    a = args.get('arm', 0)
    s = robo.state(arm=a)
    u = 0.01 * s.world_scale
    target = list(args['xyz'])
    g = s.grasp_point
    if args['gripper'] >= 0 and (not s.holding) and (g is not None):
        near = math.hypot(target[0] - g[0], target[1] - g[1]) <= 1.0 * u
        low = abs(target[2] - g[2]) <= 0.08 * u
        other_holds = False
        if s.n_arms == 2 and near:
            other = robo.state(arm=1 - a)
            other_holds = other.holding
        if near and low:
            target = list(g)
            if other_holds and args.get('target_pitch') is not None:
                target[0] += 0.08 * u
            values['xyz'] = target
            clip = args.get('step_clip')
            if clip is None:
                clip = 0.4 * u
            values['step_clip'] = min(clip, 0.4 * u)
            tol = args.get('tol')
            if tol is not None:
                values['tol'] = min(tol, 0.02 * u)
        elif other_holds and near and (0.08 * u < target[2] - g[2] <= 5.0 * u):
            target[0] = g[0]
            target[1] = g[1]
            if args.get('target_pitch') is not None:
                target[0] += 0.08 * u
            values['xyz'] = target
        if near and args.get('target_yaw') is not None and (s.object_yaw is not None):
            angle = s.object_yaw
            reference = args['target_yaw']
            while angle - reference > math.pi / 2:
                angle -= math.pi
            while angle - reference < -math.pi / 2:
                angle += math.pi
            values['target_yaw'] = angle
    anchor = memory.get('anchor')
    if args['gripper'] < 0 and memory.get('closed_arm') == a and (anchor is not None):
        if not s.holding and math.hypot(target[0] - anchor[0], target[1] - anchor[1]) <= 0.2 * u and (target[2] > anchor[2] + 0.5 * u):
            target[2] = min(target[2], anchor[2] + 3.5 * u)
            values['xyz'] = target
            clip = args.get('step_clip')
            if clip is None:
                clip = 0.4 * u
            values['step_clip'] = min(clip, 0.4 * u)
        memory['closed_arm'] = None
    result = original(values)
    memory['last_arm'] = a
    memory['last_reached'] = result.reached
    memory['last_rot_kind'] = result.rot_kind
    return result
    if False:
        dwell = None

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group.get('has_grip', False) and True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    target = args['xyz']
    safe = not s.holding and args['gripper'] >= 0
    if s.grasp_point is not None:
        safe = safe and target[2] >= s.grasp_point[2] + 0.8 * u and (s.tip_pos[2] >= s.grasp_point[2] + 0.8 * u)
    distance = np.linalg.norm(np.array(target) - np.array(s.tip_pos))
    if safe and distance > 2.0 * u:
        clip = args.get('step_clip')
        if clip is None:
            clip = 0.4 * u
        values['step_clip'] = max(clip, u)
    result = original(values)
    return result
    if False:
        s0 = None
        s1 = None

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and False

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return not group.get('has_grip', False) and True

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    s0 = robo.state(arm=0)
    s1 = robo.state(arm=1)
    u = 0.01 * s0.world_scale
    safe = not s0.holding and (not s1.holding) and (args['gripper0'] >= 0) and (args['gripper1'] >= 0)
    if s0.grasp_point is not None:
        safe = safe and args['xyz0'][2] >= s0.grasp_point[2] + 0.8 * u and (s0.tip_pos[2] >= s0.grasp_point[2] + 0.8 * u)
    if s1.grasp_point is not None:
        safe = safe and args['xyz1'][2] >= s1.grasp_point[2] + 0.8 * u and (s1.tip_pos[2] >= s1.grasp_point[2] + 0.8 * u)
    distance = max(np.linalg.norm(np.array(args['xyz0']) - np.array(s0.tip_pos)), np.linalg.norm(np.array(args['xyz1']) - np.array(s1.tip_pos)))
    if safe and distance > 2.0 * u:
        clip = args.get('step_clip')
        if clip is None:
            clip = 0.4 * u
        values['step_clip'] = max(clip, u)
    result = original(values)
    return result
    if False:
        s = None
        target = None

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    a = args.get('arm', 0)
    s = robo.state(arm=a)
    u = 0.01 * s.world_scale
    if args['close']:
        memory['anchor'] = s.grasp_point
        memory['closed_arm'] = a
        if not s.holding:
            other_holds = False
            if s.n_arms == 2:
                other_holds = robo.state(arm=1 - a).holding
            dwell = 3 if other_holds else 4
            if s.steps_left > dwell + 6:
                values['steps'] = max(args.get('steps', 4), dwell)
    else:
        memory['closed_arm'] = None
    result = original(values)
    memory['blocked'] = result.jaws_blocked
    return result
    if False:
        anchor = None
        angle = None
        clip = None
        g = None
        low = None
        near = None
        other = None
        reference = None
        target = None
        tol = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return not group.get('has_grip', False) and False
import json
hs_policy = {'kind': 'learned', 'models': {'contact_anchor_chain_s1': {'scope': 'psm', 'coefficients': [-0.011533868672305166, 0.0052888046861140426, -0.005639489284470952, -0.0038008860223683544, 0.0007160135054741399, -0.005121121533508476, 0.0, 0.0, -0.005333946324582507, -0.012786684239810876, 0.012786672705942193, 0.0, -0.003196672501686314, -1.1533868676831973e-08, 0.0, 0.0, 0.0015795849435291415], 'lower': [0.0, 0.2, 2.6376, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.9, 9.0722, 2.5000042319964177, 0.388200000000003, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 10, 'scene_clusters': 6}, 'empty_traversal_clip_s1': {'scope': 'psm', 'coefficients': [-0.007541621832798312, -0.00024296520483186608, -0.0008871740370719154, -0.0008741603677818352, 0.0002991897233425686, -0.0005218059931586883, 0.0002886174824221941, 0.0, -0.0005120869981135336, -7.541621830102508e-09, 0.0, -0.0025686278751467476, -9.427027287230708e-10, 0.0, -0.002568627875146748, 0.0, -7.317507081140233e-05], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.14], 'upper': [1.0, 1.0, 9.072, 7.85915726779914, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.125, 0.0, 1.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'contact_anchor_chain_s1': 'psm', 'empty_traversal_clip_s1': 'psm'}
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
    if selected == 'contact_anchor_chain_s1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'empty_traversal_clip_s1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'contact_anchor_chain_s1' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    if selected == 'empty_traversal_clip_s1' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'contact_anchor_chain_s1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'empty_traversal_clip_s1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        pass
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)