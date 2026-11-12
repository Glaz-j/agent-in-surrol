def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    contact = False
    lift = False
    if s.n_arms == 1 and True:
        target = args['xyz']
        g = s.grasp_point
        if args['gripper'] > 0 and (not s.holding) and (g is not None):
            error = float(np.linalg.norm(np.array(target) - np.array(g)))
            if error <= 0.6 * u and abs(target[2] - g[2]) <= 0.3 * u:
                contact = True
                values['xyz'] = list(g)
                clip = args.get('step_clip')
                values['step_clip'] = min(0.3 * u, clip if clip is not None else 0.4 * u)
                tolerance = args.get('tol')
                values['tol'] = min(0.02 * u, tolerance if tolerance is not None else 0.02 * u)
                if args.get('target_yaw') is not None and s.object_yaw is not None:
                    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                    values['target_yaw'] = s.tip_euler[2] + delta
                memory['contact_arm'] = arm
                memory['contact_z'] = g[2]
                memory['closed_after_contact'] = False
        if args['gripper'] < 0 and memory.get('closed_after_contact', False) and (memory.get('contact_arm') == arm):
            lateral = float(np.linalg.norm(np.array(target[:2]) - np.array(s.tip_pos[:2])))
            if target[2] > s.tip_pos[2] + 0.5 * u and lateral <= 0.6 * u:
                lift = True
                values['xyz'] = [s.tip_pos[0], s.tip_pos[1], target[2]]
                clip = args.get('step_clip')
                values['step_clip'] = min(0.4 * u, clip if clip is not None else 0.4 * u)
            memory['closed_after_contact'] = False
    elif s.n_arms == 1 and False:
        if args['close'] and memory.get('contact_arm') == arm and memory.get('approach_reached', False):
            if not s.holding and s.steps_left >= 16:
                values['steps'] = min(20, max(5, args.get('steps', 4)))
        elif not args['close']:
            memory['closed_after_contact'] = False
    result = original(values)
    if contact:
        memory['approach_reached'] = result.reached
    if lift and (not result.terminated) and (not result.truncated):
        after = robo.state(arm=arm)
        memory['lift_holding'] = after.holding
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group.get('has_grip', False) and True and (args['gripper'] > 0)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    g = s.grasp_point
    u = 0.01 * s.world_scale
    if s.n_arms == 1 and (not s.holding) and (g is not None):
        target = args['xyz']
        lateral = float(np.linalg.norm(np.array(target[:2]) - np.array(g[:2])))
        travel = float(np.linalg.norm(np.array(target) - np.array(s.tip_pos)))
        if lateral <= 0.5 * u and target[2] >= g[2] + 1.5 * u and (travel > 2 * u):
            values['step_clip'] = u
            if args.get('target_yaw') is not None and s.object_yaw is not None:
                delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                values['target_yaw'] = s.tip_euler[2] + delta
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    contact = False
    lift = False
    if s.n_arms == 1 and False:
        target = args['xyz']
        g = s.grasp_point
        if args['gripper'] > 0 and (not s.holding) and (g is not None):
            error = float(np.linalg.norm(np.array(target) - np.array(g)))
            if error <= 0.6 * u and abs(target[2] - g[2]) <= 0.3 * u:
                contact = True
                values['xyz'] = list(g)
                clip = args.get('step_clip')
                values['step_clip'] = min(0.3 * u, clip if clip is not None else 0.4 * u)
                tolerance = args.get('tol')
                values['tol'] = min(0.02 * u, tolerance if tolerance is not None else 0.02 * u)
                if args.get('target_yaw') is not None and s.object_yaw is not None:
                    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                    values['target_yaw'] = s.tip_euler[2] + delta
                memory['contact_arm'] = arm
                memory['contact_z'] = g[2]
                memory['closed_after_contact'] = False
        if args['gripper'] < 0 and memory.get('closed_after_contact', False) and (memory.get('contact_arm') == arm):
            lateral = float(np.linalg.norm(np.array(target[:2]) - np.array(s.tip_pos[:2])))
            if target[2] > s.tip_pos[2] + 0.5 * u and lateral <= 0.6 * u:
                lift = True
                values['xyz'] = [s.tip_pos[0], s.tip_pos[1], target[2]]
                clip = args.get('step_clip')
                values['step_clip'] = min(0.4 * u, clip if clip is not None else 0.4 * u)
            memory['closed_after_contact'] = False
    elif s.n_arms == 1 and True:
        if args['close'] and memory.get('contact_arm') == arm and memory.get('approach_reached', False):
            if not s.holding and s.steps_left >= 16:
                values['steps'] = min(20, max(5, args.get('steps', 4)))
        elif not args['close']:
            memory['closed_after_contact'] = False
    result = original(values)
    if args['close'] and memory.get('contact_arm') == arm and memory.get('approach_reached', False):
        memory['closed_after_contact'] = not result.terminated and (not result.truncated)
        memory['closure_blocked'] = result.jaws_blocked
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return not group.get('has_grip', False) and False and (args['gripper'] > 0)

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    g = s.grasp_point
    u = 0.01 * s.world_scale
    if s.n_arms == 1 and (not s.holding) and (g is not None):
        target = args['xyz']
        lateral = float(np.linalg.norm(np.array(target[:2]) - np.array(g[:2])))
        travel = float(np.linalg.norm(np.array(target) - np.array(s.tip_pos)))
        if lateral <= 0.5 * u and target[2] >= g[2] + 1.5 * u and (travel > 2 * u):
            values['step_clip'] = u
            if args.get('target_yaw') is not None and s.object_yaw is not None:
                delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                values['target_yaw'] = s.tip_euler[2] + delta
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'anchored_contact_chain_v1': {'scope': 'psm', 'coefficients': [-0.013066110735020587, 0.0007130692015875585, -0.0010549645227878462, -0.00024640064708232357, -0.005121501484047317, 0.0051018856731183115, 0.0, 0.0, -6.533055355193907e-09, -0.0020409250408201293, 0.002040911974709409, 0.0, -0.0005102328934688714, -1.3066110711468755e-08, 0.0, 0.0, -0.0004794923563989075], 'lower': [0.0, 0.2, 3.1724, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.12], 'upper': [1.0, 0.86, 7.3766, 2.5096438153650404, 0.0, 0.0, 0.0, 0.5, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 6}, 'empty_hover_acceleration_v1': {'scope': 'psm', 'coefficients': [-0.27581635542548993, 0.11609881889200044, -0.11572224296863659, -0.0428779613749254, 0.04484050729798442, -0.06192535510684029, 0.18033521314932904, 0.0, -1.3790817773838856e-07, -2.758163554772382e-07, 0.0, 0.0, -3.447704443465774e-08, 0.0, 0.0, 0.0, 0.002733291590287168], 'lower': [0.0, 0.28, 1.0662, 1.0966004741928563, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 8.0526, 9.773931796365266, 1.0968, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'anchored_contact_chain_v1': 'psm', 'empty_hover_acceleration_v1': 'psm'}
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
    if selected == 'anchored_contact_chain_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'empty_hover_acceleration_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_1_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': False}, sort_keys=True))
    return hs_native_move_to(args)

def hs_native_set_gripper(values):
    return robo.set_gripper(close=values['close'], arm=values['arm'], steps=values['steps'])

def hs_call_set_gripper(context, arg0, arg1, arg2):
    args = {'close': arg0, 'arm': arg1, 'steps': arg2}
    selected = hs_choose(context, 'set_gripper', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 'anchored_contact_chain_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'empty_hover_acceleration_v1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_1_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.')
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '05ca73d1d2c7afa51053690ae8a5caa24cb5e22b3c1a8f88011035ae76f8bb59'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=u, arg7=15, arg2=0, arg4=None, arg5=None))