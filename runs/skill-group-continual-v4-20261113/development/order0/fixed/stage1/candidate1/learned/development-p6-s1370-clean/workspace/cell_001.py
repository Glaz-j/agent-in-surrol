def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) or args.get('gripper', -1) >= 0

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1:
        result = original(values)
        return result
    u = 0.01 * s.world_scale
    if args['gripper'] >= 0 and (not s.holding) and (s.grasp_point is not None):
        g = s.grasp_point
        lateral = np.linalg.norm(np.array(args['xyz'][:2]) - np.array(g[:2]))
        dz = args['xyz'][2] - g[2]
        if lateral < 0.5 * u and abs(dz) < 0.6 * u:
            values['step_clip'] = 0.4 * u
            memory['descent'] = True
            memory['yaw_requested'] = args.get('target_yaw') is not None
        elif lateral < 0.5 * u and dz > 0.6 * u:
            values['step_clip'] = u
    elif args['gripper'] < 0 and memory.get('closed', False):
        if np.linalg.norm(np.array(args['xyz'][:2]) - np.array(s.tip_pos[:2])) < 0.3 * u and args['xyz'][2] > s.tip_pos[2] + 0.5 * u:
            values['step_clip'] = 0.5 * u
    result = original(values)
    return result
    if False:
        repair = None
        t = None
        yaw = None

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', 1) < 0 and (not group.get('has_grip', False))

def hs_version_1_move_to(method, args, memory, features, group, original):
    result = original(args)
    if result.terminated or result.truncated or (not result.reached):
        return result
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    p = s.place_point if s.place_point is not None else s.desired_goal
    fixture = np.linalg.norm(np.array(p[:2]) - np.array(s.desired_goal[:2])) > 0.02 * u
    if s.n_arms == 1 and s.holding and (not fixture) and (s.steps_left > 0):
        over_goal = np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(p[:2])) < 0.05 * u
        target_at_goal = np.linalg.norm(np.array(args['xyz'][:2]) - np.array(p[:2])) < 0.05 * u
        if over_goal and target_at_goal and (abs(s.tip_pos[2] - p[2]) > 0.02 * u):
            result = robo.move_to(list(p), gripper=-1, arm=args.get('arm', 0), step_clip=0.4 * u, tol=0.02 * u, max_steps=min(8, s.steps_left))
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) or False

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1:
        result = original(values)
        return result
    u = 0.01 * s.world_scale
    result = original(values)
    memory['closed'] = args['close']
    if not args['close'] or result.terminated or result.truncated:
        return result
    if memory.get('descent', False) and (not memory.get('retried', False)) and (not result.jaws_blocked) and (result.jaw_opening_final < 0.05) and (not result.grasp_constraint):
        t = robo.state(arm=args.get('arm', 0))
        if not t.holding and t.grasp_point is not None and (t.steps_left >= 26) and (np.linalg.norm(np.array(t.tip_pos) - np.array(t.grasp_point)) < 0.8 * u):
            memory['retried'] = True
            result = robo.set_gripper(False, arm=args.get('arm', 0), steps=2)
            if result.terminated or result.truncated:
                return result
            t = robo.state(arm=args.get('arm', 0))
            if t.grasp_point is None:
                return result
            yaw = t.object_yaw if memory.get('yaw_requested', False) else None
            repair = robo.move_to(list(t.grasp_point), gripper=1, arm=args.get('arm', 0), target_yaw=yaw, step_clip=0.3 * u, tol=0.02 * u, max_steps=4)
            if repair.terminated or repair.truncated:
                return result
            result = robo.set_gripper(True, arm=args.get('arm', 0), steps=4)
    return result
    if False:
        dz = None
        g = None
        lateral = None
import json
hs_policy = {'kind': 'learned', 'models': {'air_closure_retry_v2': {'scope': 'psm', 'coefficients': [-0.20751536685489141, 0.05501036046188041, -0.007393376634829177, 0.07181562820523409, -0.05637577780268799, -0.007810212599488808, 0.05641008482661717, 0.0, -1.0375768359216252e-07, 0.04111391138165337, -0.04111411889702165, 0.0, -2.593942089799028e-08, -0.041114118897021636, 0.0, 0.0, 0.009862703720653367], 'lower': [0.0, 0.2, 1.0662, 0.0, -5.788400000000005, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.12], 'upper': [1.0, 1.0, 7.8591999999999995, 9.773931796365266, 1.0968, 1.0, 0.0, 0.5, 1.0, 1.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}, 'native_vertical_completion_v2': {'scope': 'psm', 'coefficients': [0.003252488982068207, 0.0006922430118669093, 0.0011482129822937622, -0.0018248654613539272, 0.0005604533400179733, -0.0009034909155453768, -0.00201450214269452, 0.0, 1.6262444866166848e-09, 3.2524889732192012e-09, 0.0, 0.0, 4.0656112165230895e-10, 0.0, 0.0, 0.0, 8.393602734603141e-05], 'lower': [0.0, 0.28, 1.0662, 1.0966004741928563, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 8.0526, 9.773931796365266, 1.0968, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'air_closure_retry_v2': 'psm', 'native_vertical_completion_v2': 'psm'}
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
    if selected == 'air_closure_retry_v2' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'native_vertical_completion_v2' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'air_closure_retry_v2' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': False, 'key': '2b375a1e5ef1c766fa6aa8f59f6ea97bc342fc360df384873dc183746051469a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
p = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.')
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=u, arg7=15, arg2=0, arg4=None, arg5=None))