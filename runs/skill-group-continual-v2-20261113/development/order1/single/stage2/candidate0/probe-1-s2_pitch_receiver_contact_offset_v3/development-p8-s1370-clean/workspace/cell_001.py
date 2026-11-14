def hs_guard_0_move_to(method, args, memory, features, group):
    return features['arm_count'] == 0.5 and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    contact = False
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    target = np.array(args['xyz'], dtype=float)
    if args['gripper'] > 0 and (not s.holding) and (s.grasp_point is not None):
        g = np.array(s.grasp_point, dtype=float)
        lateral = float(np.linalg.norm(target[:2] - g[:2]))
        contact = lateral <= 0.5 * u and abs(float(target[2] - g[2])) <= 0.25 * u
        yaw = args.get('target_yaw')
        if yaw is not None:
            values['target_yaw'] = yaw + math.pi * math.floor((s.tip_euler[2] - yaw) / math.pi + 0.5)
        if contact:
            memory['source_contact'] = target.tolist()
            memory['contact'] = g.tolist()
            memory['contact_arm'] = arm
            memory['closed'] = False
            values['xyz'] = g.tolist()
            clip = args.get('step_clip')
            values['step_clip'] = min(0.3 * u, 0.4 * u if clip is None else clip)
            tol = args.get('tol')
            values['tol'] = min(0.02 * u, 0.02 * u if tol is None else tol)
        elif target[2] >= g[2] + u and float(np.linalg.norm(target - np.array(s.tip_pos))) > 2 * u:
            values['step_clip'] = u
    elif args['gripper'] < 0 and memory.get('closed', False) and (memory.get('contact_arm', -1) == arm):
        old = np.array(memory['source_contact'], dtype=float)
        anchor = np.array(memory['contact'], dtype=float)
        if float(np.linalg.norm(target[:2] - old[:2])) <= 0.25 * u and target[2] > old[2] + 0.5 * u:
            values['xyz'] = [float(anchor[0]), float(anchor[1]), float(anchor[2] + target[2] - old[2])]
        memory['closed'] = False
    result = original(values)
    if contact:
        memory['contact_reached'] = result.reached
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return features['arm_count'] == 1.0 and True and (args['gripper'] > 0) and (args.get('target_pitch') != None)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if not s.holding and s.grasp_point is not None:
        donor = robo.state(arm=1 - arm)
        if donor.holding:
            u = 0.01 * s.world_scale
            target = np.array(args['xyz'], dtype=float)
            g = np.array(s.grasp_point, dtype=float)
            lateral = float(np.linalg.norm(target[:2] - g[:2]))
            height = float(target[2] - g[2])
            if lateral <= 0.25 * u and -0.05 * u <= height <= 0.4 * u:
                if memory.get('receiver_arm', -1) != arm:
                    memory['receiver_arm'] = arm
                    memory['receiver_source'] = g.tolist()
                    memory['receiver_anchor'] = [float(g[0] + 0.0008 * s.world_scale), float(g[1]), float(g[2])]
                source = np.array(memory['receiver_source'], dtype=float)
                anchor = np.array(memory['receiver_anchor'], dtype=float)
                if float(np.linalg.norm(target[:2] - source[:2])) <= 0.25 * u:
                    values['xyz'] = [float(anchor[0]), float(anchor[1]), float(anchor[2] + target[2] - source[2])]
                    tol = args.get('tol')
                    values['tol'] = min(0.02 * u, 0.02 * u if tol is None else tol)
    result = original(values)
    return result

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return features['arm_count'] == 0.5 and False

def hs_version_0_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    contact = False
    result = original(values)
    return result

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return features['arm_count'] == 1.0 and False and (args['gripper'] > 0) and (args.get('target_pitch') != None)

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if not s.holding and s.grasp_point is not None:
        donor = robo.state(arm=1 - arm)
        if donor.holding:
            u = 0.01 * s.world_scale
            target = np.array(args['xyz'], dtype=float)
            g = np.array(s.grasp_point, dtype=float)
            lateral = float(np.linalg.norm(target[:2] - g[:2]))
            height = float(target[2] - g[2])
            if lateral <= 0.25 * u and -0.05 * u <= height <= 0.4 * u:
                if memory.get('receiver_arm', -1) != arm:
                    memory['receiver_arm'] = arm
                    memory['receiver_source'] = g.tolist()
                    memory['receiver_anchor'] = [float(g[0] + 0.0008 * s.world_scale), float(g[1]), float(g[2])]
                source = np.array(memory['receiver_source'], dtype=float)
                anchor = np.array(memory['receiver_anchor'], dtype=float)
                if float(np.linalg.norm(target[:2] - source[:2])) <= 0.25 * u:
                    values['xyz'] = [float(anchor[0]), float(anchor[1]), float(anchor[2] + target[2] - source[2])]
                    tol = args.get('tol')
                    values['tol'] = min(0.02 * u, 0.02 * u if tol is None else tol)
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return features['arm_count'] == 0.5 and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    contact = False
    if args['close'] and memory.get('contact_arm', -1) == args.get('arm', 0):
        memory['closed'] = True
    elif not args['close']:
        memory['closed'] = False
    result = original(values)
    if args['close']:
        memory['closure_blocked'] = result.jaws_blocked
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return features['arm_count'] == 1.0 and False and (args['gripper'] > 0) and (args.get('target_pitch') != None)

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if not s.holding and s.grasp_point is not None:
        donor = robo.state(arm=1 - arm)
        if donor.holding:
            u = 0.01 * s.world_scale
            target = np.array(args['xyz'], dtype=float)
            g = np.array(s.grasp_point, dtype=float)
            lateral = float(np.linalg.norm(target[:2] - g[:2]))
            height = float(target[2] - g[2])
            if lateral <= 0.25 * u and -0.05 * u <= height <= 0.4 * u:
                if memory.get('receiver_arm', -1) != arm:
                    memory['receiver_arm'] = arm
                    memory['receiver_source'] = g.tolist()
                    memory['receiver_anchor'] = [float(g[0] + 0.0008 * s.world_scale), float(g[1]), float(g[2])]
                source = np.array(memory['receiver_source'], dtype=float)
                anchor = np.array(memory['receiver_anchor'], dtype=float)
                if float(np.linalg.norm(target[:2] - source[:2])) <= 0.25 * u:
                    values['xyz'] = [float(anchor[0]), float(anchor[1]), float(anchor[2] + target[2] - source[2])]
                    tol = args.get('tol')
                    values['tol'] = min(0.02 * u, 0.02 * u if tol is None else tol)
    result = original(values)
    return result
import json
hs_policy = {'kind': 'probe', 'index': 1, 'version': 's2_pitch_receiver_contact_offset_v3'}
hs_version_scopes = {'s2_live_contact_anchored_lift_v3': 'psm', 's2_pitch_receiver_contact_offset_v3': 'psm'}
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
    if selected == 's2_live_contact_anchored_lift_v3' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 's2_pitch_receiver_contact_offset_v3' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 's2_live_contact_anchored_lift_v3' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both'}, sort_keys=True))
        return result
    if selected == 's2_pitch_receiver_contact_offset_v3' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 's2_live_contact_anchored_lift_v3' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 's2_pitch_receiver_contact_offset_v3' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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