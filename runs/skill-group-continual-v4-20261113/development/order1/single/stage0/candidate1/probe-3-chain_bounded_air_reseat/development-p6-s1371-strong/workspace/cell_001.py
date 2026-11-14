def hs_guard_0_move_to(method, args, memory, features, group):
    return True

def hs_version_0_move_to(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    fixture = s.place_point is not None and abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u
    if s.n_arms != 1 or not fixture:
        return original(args)
    values = dict(args)
    target = np.array(args['xyz'])
    if args['gripper'] > 0 and (not s.holding) and (s.grasp_point is not None):
        g = np.array(s.grasp_point)
        if float(np.linalg.norm(target - g)) <= 0.5 * u:
            values['xyz'] = g.tolist()
            values['tol'] = 0.02 * u
            values['step_clip'] = 0.4 * u
            memory['baseline'] = g.tolist()
            if args.get('target_yaw') is not None and args.get('target_pitch') is None and (s.object_yaw is not None):
                delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                values['target_yaw'] = s.tip_euler[2] + delta
    if args['gripper'] < 0 and memory.get('closed', False) and (memory.get('baseline') is not None):
        g = np.array(memory['baseline'])
        if float(np.linalg.norm(target[:2] - g[:2])) <= 0.3 * u and target[2] > g[2] + 0.5 * u:
            values['gripper'] = -1
            values['step_clip'] = min(args['step_clip'] if args.get('step_clip') is not None else 0.4 * u, 0.4 * u)
            memory['checking_lift'] = True
    result = original(values)
    if args['gripper'] > 0 and memory.get('baseline') is not None:
        memory['approach_ready'] = result.reached and result.angle_reached
    if memory.get('checking_lift', False):
        after = robo.state(arm=args.get('arm', 0))
        memory['lift_holding'] = after.holding
        memory['closed'] = False
        memory['checking_lift'] = False
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return True

def hs_version_1_move_to(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    fixture = s.place_point is not None and abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u
    if s.n_arms != 1 or not fixture:
        return original(args)
    values = dict(args)
    if args['gripper'] > 0 and (not s.holding) and (s.grasp_point is not None):
        g = np.array(s.grasp_point)
        if float(np.linalg.norm(np.array(args['xyz']) - g)) <= 0.5 * u:
            values['xyz'] = g.tolist()
            values['tol'] = 0.02 * u
            values['step_clip'] = 0.4 * u
            memory['baseline'] = g.tolist()
            if args.get('target_yaw') is not None and args.get('target_pitch') is None and (s.object_yaw is not None):
                delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                values['target_yaw'] = s.tip_euler[2] + delta
    result = original(values)
    if args['gripper'] > 0 and memory.get('baseline') is not None:
        memory['ready'] = result.reached and result.angle_reached
        memory['yaw_mode'] = result.rot_kind == 'yaw'
    return result
    if False:
        approach = None
        drift = None
        live = None
        opened = None
        reserve = None
        travel = None

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    fixture = s.place_point is not None and abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u
    if s.n_arms != 1 or not fixture:
        return original(args)
    values = dict(args)
    if args.get('close', True) and memory.get('approach_ready', False) and (s.steps_left >= 25):
        values['steps'] = max(args.get('steps', 4), 5)
    result = original(values)
    memory['closed'] = bool(args.get('close', True))
    memory['contact_hint'] = result.jaws_blocked
    memory['closure_holding'] = result.grasp_constraint
    return result
    if False:
        after = None
        delta = None
        g = None
        target = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return True

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    fixture = s.place_point is not None and abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u
    if s.n_arms != 1 or not fixture:
        return original(args)
    values = dict(args)
    result = original(values)
    if not args.get('close', True) or result.terminated or result.truncated:
        return result
    if result.grasp_constraint or result.jaws_blocked or result.jaw_opening_final >= 0.04:
        return result
    if not memory.get('ready', False) or not memory.get('yaw_mode', False) or memory.get('retried', False):
        return result
    live = robo.state(arm=args.get('arm', 0))
    if live.holding or live.grasp_point is None or live.place_point is None or (live.object_yaw is None):
        return result
    g = np.array(live.grasp_point)
    drift = float(np.linalg.norm(g - np.array(memory['baseline'])))
    travel = float(np.linalg.norm(np.array(live.place_point)[:2] - g[:2]))
    reserve = int(math.ceil(3.5 / 0.4)) + int(math.ceil(travel / (0.8 * u))) + 8
    if drift < 0.04 * u or drift > 0.5 * u or live.steps_left < reserve + 8:
        return result
    memory['retried'] = True
    opened = robo.set_gripper(False, arm=args.get('arm', 0), steps=1)
    if opened.terminated or opened.truncated:
        return opened
    delta = (live.object_yaw - live.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    approach = robo.move_to(g.tolist(), gripper=1, arm=args.get('arm', 0), target_yaw=live.tip_euler[2] + delta, tol=0.02 * u, step_clip=0.4 * u, max_steps=3)
    if approach.terminated or approach.truncated:
        return opened
    if not approach.reached or not approach.angle_reached:
        return opened
    result = robo.set_gripper(True, arm=args.get('arm', 0), steps=4)
    memory['baseline'] = g.tolist()
    return result
import json
hs_policy = {'kind': 'probe', 'index': 3, 'version': 'chain_bounded_air_reseat'}
hs_version_scopes = {'chain_contact_feedback': 'psm', 'chain_bounded_air_reseat': 'psm'}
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
    if selected == 'chain_contact_feedback' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'chain_bounded_air_reseat' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'chain_contact_feedback' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'chain_bounded_air_reseat' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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