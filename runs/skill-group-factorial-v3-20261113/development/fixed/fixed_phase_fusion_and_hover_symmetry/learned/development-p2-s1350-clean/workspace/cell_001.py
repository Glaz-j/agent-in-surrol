def hs_guard_0_move_to(method, args, memory, features, group):
    return 'move_to' in group['methods'] and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    phase = ''
    if args['gripper'] < 0 or group['has_grip']:
        arm = args.get('arm', 0)
        s = robo.state(arm=arm)
        u = 0.01 * s.world_scale
        target = np.array(args['xyz'], dtype=float)
        clip = args.get('step_clip')
        if clip is None:
            clip = 0.4 * u
        distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
        if group['has_grip']:
            if args['gripper'] >= 0 and (not s.holding) and (s.grasp_point is not None):
                if np.linalg.norm(target - np.array(s.grasp_point)) <= 0.2 * u:
                    memory['anchor'] = list(args['xyz'])
                    memory['arm'] = arm
                    memory['closed'] = False
                    phase = 'approach'
            elif args['gripper'] < 0 and memory.get('closed', False) and (memory.get('arm') == arm):
                anchor = memory['anchor']
                if np.linalg.norm(target[:2] - np.array(anchor[:2])) <= 0.2 * u and target[2] > anchor[2] + u:
                    phase = 'lift'
                    memory['closed'] = False
            if phase and s.steps_left > 12:
                needed = int(math.ceil(distance / clip)) + 1
                if needed > args.get('max_steps', 40):
                    values['max_steps'] = max(args.get('max_steps', 40), min(needed, s.steps_left - 12))
        p = s.place_point
        if not phase and args['gripper'] < 0 and s.holding and (p is not None) and (s.steps_left > 6):
            fixture = np.linalg.norm(np.array(p[:2]) - np.array(s.desired_goal[:2])) > 0.02 * u
            destination = np.linalg.norm(target[:2] - np.array(p[:2])) <= 0.3 * u
            if fixture and destination and (target[2] >= p[2] + u):
                needed = int(math.ceil(distance / clip)) + 2
                values['max_steps'] = min(s.steps_left - 6, max(args.get('max_steps', 40), needed))
    result = original(values)
    if phase == 'approach':
        memory['arrived'] = result.reached
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return group['action_count'] == 1 and (not group['has_grip']) and True and (args.get('gripper', -1) >= 0) and (args.get('target_yaw') is not None) and (args.get('target_pitch') is None)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    g = s.grasp_point
    if not s.holding and g is not None and (s.object_yaw is not None):
        target = np.array(args['xyz'], dtype=float)
        above = target[2] >= g[2] + u
        centered = np.linalg.norm(target[:2] - np.array(g[:2])) <= 0.3 * u
        yaw = args['target_yaw']
        alignment = 0.5 * math.atan2(math.sin(2 * (yaw - s.object_yaw)), math.cos(2 * (yaw - s.object_yaw)))
        if above and centered and (abs(alignment) <= 0.04):
            current = s.tip_euler[2]
            delta = yaw - current
            turn = math.atan2(math.sin(delta), math.cos(delta))
            symmetric_turn = 0.5 * math.atan2(math.sin(2 * delta), math.cos(2 * delta))
            if abs(turn) > abs(symmetric_turn) + 0.04:
                values['target_yaw'] = current + symmetric_turn
    result = original(values)
    return result

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return 'move_to' in group['methods'] and False

def hs_version_0_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    phase = ''
    result = original(values)
    return result

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return group['action_count'] == 1 and (not group['has_grip']) and False and (args.get('gripper', -1) >= 0) and (args.get('target_yaw') is not None) and (args.get('target_pitch') is None)

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    g = s.grasp_point
    if not s.holding and g is not None and (s.object_yaw is not None):
        target = np.array(args['xyz'], dtype=float)
        above = target[2] >= g[2] + u
        centered = np.linalg.norm(target[:2] - np.array(g[:2])) <= 0.3 * u
        yaw = args['target_yaw']
        alignment = 0.5 * math.atan2(math.sin(2 * (yaw - s.object_yaw)), math.cos(2 * (yaw - s.object_yaw)))
        if above and centered and (abs(alignment) <= 0.04):
            current = s.tip_euler[2]
            delta = yaw - current
            turn = math.atan2(math.sin(delta), math.cos(delta))
            symmetric_turn = 0.5 * math.atan2(math.sin(2 * delta), math.cos(2 * delta))
            if abs(turn) > abs(symmetric_turn) + 0.04:
                values['target_yaw'] = current + symmetric_turn
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return 'move_to' in group['methods'] and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    phase = ''
    result = original(values)
    if memory.get('arm') == args.get('arm', 0):
        memory['closed'] = bool(args['close'] and memory.get('arrived', False))
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return group['action_count'] == 1 and (not group['has_grip']) and False and (args.get('gripper', -1) >= 0) and (args.get('target_yaw') is not None) and (args.get('target_pitch') is None)

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    g = s.grasp_point
    if not s.holding and g is not None and (s.object_yaw is not None):
        target = np.array(args['xyz'], dtype=float)
        above = target[2] >= g[2] + u
        centered = np.linalg.norm(target[:2] - np.array(g[:2])) <= 0.3 * u
        yaw = args['target_yaw']
        alignment = 0.5 * math.atan2(math.sin(2 * (yaw - s.object_yaw)), math.cos(2 * (yaw - s.object_yaw)))
        if above and centered and (abs(alignment) <= 0.04):
            current = s.tip_euler[2]
            delta = yaw - current
            turn = math.atan2(math.sin(delta), math.cos(delta))
            symmetric_turn = 0.5 * math.atan2(math.sin(2 * delta), math.cos(2 * delta))
            if abs(turn) > abs(symmetric_turn) + 0.04:
                values['target_yaw'] = current + symmetric_turn
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'empty_hover_yaw_symmetry_v1': {'scope': 'psm', 'coefficients': [-1.015065292394203, 0.0, -1.0150652923479608e-06, 0.041659047271872585, 0.08206928207440158, -0.055508942040680825, 0.0, 0.0, 0.03828771940600292, -1.0150652925206319e-06, 0.0, 0.07657645387729767, -1.268831615653057e-07, 0.0, 0.07657645387729767, 0.0, -0.0027129273340225956], 'lower': [0.0, 1.0, 3.7716, 4.671662290876768, -1.2400000000000055, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.18], 'upper': [0.0, 1.0, 9.533999999999999, 7.692717244251215, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.125, 0.0, 1.0, 0.0, 0.26], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 12, 'scene_clusters': 6}, 'manipulation_budget_union_v2': {'scope': 'psm', 'coefficients': [0.0, 0.0, 0.0, -0.0, -0.0, -0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'lower': [0.0, 1.0, 3.7716, 4.671662290876768, -1.2400000000000055, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.18], 'upper': [0.0, 1.0, 9.533999999999999, 7.692717244251215, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.125, 0.0, 1.0, 0.0, 0.26], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 12, 'scene_clusters': 6}}, 'threshold': 0.0}
hs_version_scopes = {'manipulation_budget_union_v2': 'psm', 'empty_hover_yaw_symmetry_v1': 'psm'}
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
    if selected == 'manipulation_budget_union_v2' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'empty_hover_yaw_symmetry_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'manipulation_budget_union_v2' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both'}, sort_keys=True))
        return result
    if selected == 'empty_hover_yaw_symmetry_v1' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'manipulation_budget_union_v2' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'empty_hover_yaw_symmetry_v1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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