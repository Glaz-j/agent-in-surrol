def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('target_yaw') != None and args.get('gripper', -1) > 0 or memory.get('yaw_chain', False)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm)
    if not memory.get('yaw_chain', False):
        if s.n_arms != 2 or s.holding or s.grasp_point == None:
            return original(values)
        donor = robo.state(1 - arm)
        if not donor.holding:
            return original(values)
        memory['yaw_chain'] = True
        memory['receiver'] = arm
    if arm == memory['receiver'] and args['gripper'] > 0 and (s.grasp_point != None):
        u = 0.01 * s.world_scale
        g = s.grasp_point
        target = list(args['xyz'])
        target[0] = g[0]
        target[1] = g[1]
        if target[2] <= g[2] + 0.5 * u:
            target[2] = g[2]
        values['xyz'] = target
        if s.object_yaw != None:
            delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
            values['target_yaw'] = s.tip_euler[2] + delta
        values['max_steps'] = min(max(args.get('max_steps', 40), 5), max(1, s.steps_left))
        result = original(values)
        memory['approach_reached'] = result.reached
        return result
    return original(values)

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) > 0 and args.get('target_yaw') == None and (args.get('target_pitch') == None) and group['has_grip'] or memory.get('pickup_chain', False)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if not memory.get('pickup_chain', False):
        s = robo.state(arm)
        if s.holding or s.grasp_point == None:
            return original(values)
        if s.n_arms == 2:
            other = robo.state(1 - arm)
            if other.holding:
                return original(values)
        u = 0.01 * s.world_scale
        error = float(np.linalg.norm(np.array(args['xyz']) - np.array(s.grasp_point)))
        if error > 0.5 * u:
            return original(values)
        memory['pickup_chain'] = True
        memory['pickup_arm'] = arm
        memory['old_anchor'] = list(args['xyz'])
        memory['fresh_anchor'] = list(s.grasp_point)
        memory['unit'] = u
        values['xyz'] = list(s.grasp_point)
        return original(values)
    if arm == memory['pickup_arm'] and args['gripper'] < 0 and memory.get('closed', False):
        old = memory['old_anchor']
        fresh = memory['fresh_anchor']
        target = args['xyz']
        lateral = math.hypot(target[0] - old[0], target[1] - old[1])
        if lateral <= 0.25 * memory['unit'] and target[2] > old[2]:
            values['xyz'] = [fresh[0] + target[0] - old[0], fresh[1] + target[1] - old[1], fresh[2] + target[2] - old[2]]
    return original(values)
    if False:
        result = None

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return memory.get('yaw_chain', False)

def hs_version_0_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    return original(values)
    if False:
        arm = None
        delta = None
        donor = None
        g = None
        result = None
        s = None
        target = None
        u = None

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return memory.get('pickup_chain', False)

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    return original(values)
    if False:
        arm = None
        error = None
        fresh = None
        lateral = None
        old = None
        other = None
        result = None
        s = None
        target = None
        u = None

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return memory.get('yaw_chain', False)

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    if memory.get('yaw_chain', False):
        arm = args.get('arm', 0)
        if args['close'] and arm == memory['receiver']:
            values['steps'] = max(args.get('steps', 4), 4)
            result = original(values)
            memory['receiver_blocked'] = result.jaws_blocked
            return result
        if not args['close'] and arm != memory['receiver'] and memory.get('receiver_blocked', False):
            values['steps'] = max(args.get('steps', 4), 3)
    return original(values)
    if False:
        delta = None
        donor = None
        g = None
        s = None
        target = None
        u = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return memory.get('pickup_chain', False)

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    if memory.get('pickup_chain', False):
        if args.get('arm', 0) == memory['pickup_arm']:
            if args['close']:
                values['steps'] = max(args.get('steps', 4), 4)
            result = original(values)
            memory['closed'] = args['close']
            return result
    return original(values)
    if False:
        arm = None
        error = None
        fresh = None
        lateral = None
        old = None
        other = None
        s = None
        target = None
        u = None
import json
hs_policy = {'kind': 'learned', 'models': {'pregrasp_anchor_chain_v1': {'scope': 'psm', 'coefficients': [0.0, 0.0, 0.0, -0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'lower': [0.0, 0.2, 2.6376, 0.0, -0.9314, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.12], 'upper': [1.0, 1.0, 9.072, 5.6932384457354335, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.125, 1.0, 1.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}, 'yaw_handoff_live_chain_v1': {'scope': 'psm', 'coefficients': [0.0, 0.0, 0.0, -0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'lower': [0.0, 0.2, 2.6376, 0.0, -0.9314, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.12], 'upper': [1.0, 1.0, 9.072, 5.6932384457354335, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.125, 1.0, 1.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'yaw_handoff_live_chain_v1': 'psm', 'pregrasp_anchor_chain_v1': 'psm'}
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
    if selected == 'yaw_handoff_live_chain_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'pregrasp_anchor_chain_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'yaw_handoff_live_chain_v1' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to_both('move_to_both', args, context['memory'], features, group, hs_native_move_to_both)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both'}, sort_keys=True))
        return result
    if selected == 'pregrasp_anchor_chain_v1' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'yaw_handoff_live_chain_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'pregrasp_anchor_chain_v1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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