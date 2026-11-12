def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    target = np.array(args['xyz'], dtype=float)
    g = s.grasp_point
    if args['gripper'] >= 0 and (not s.holding) and (g is not None):
        if np.linalg.norm(target - np.array(g)) <= 0.25 * u:
            values['xyz'] = list(g)
            values['step_clip'] = 0.4 * u
            tolerance = args.get('tol')
            values['tol'] = 0.02 * u if tolerance is None else min(tolerance, 0.02 * u)
    lifting = False
    if memory.get('pending_lift', False) and memory.get('closed_arm') == arm:
        lateral = np.linalg.norm(target[:2] - np.array(s.tip_pos[:2]))
        if target[2] > s.tip_pos[2] + 0.1 * u and lateral <= 0.25 * u:
            lifting = True
            values['gripper'] = -1.0
            clip = args.get('step_clip')
            values['step_clip'] = 0.4 * u if clip is None else min(clip, 0.4 * u)
            anchor = memory.get('anchor')
            if anchor is not None and memory.get('anchor_arm') == arm:
                target[2] = min(target[2], max(s.tip_pos[2], anchor[2] + 3.5 * u))
                values['xyz'] = target.tolist()
    result = original(values)
    memory['last_move_reached'] = result.reached
    if lifting:
        memory['pending_lift'] = False
        if not result.terminated and (not result.truncated):
            memory['holding_after_lift'] = robo.state(arm=arm).holding
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', 1) < 0 and (not group.get('has_grip', False))

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    if s.holding:
        u = 0.01 * s.world_scale
        clip = args.get('step_clip')
        values['step_clip'] = 0.4 * u if clip is None else min(clip, 0.4 * u)
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args.get('close', True):
        s = robo.state(arm=arm)
        memory['anchor'] = s.grasp_point
        memory['anchor_arm'] = arm
        values['steps'] = min(20, max(4, args.get('steps', 4)))
    result = original(values)
    memory['pending_lift'] = bool(args.get('close', True))
    memory['closed_arm'] = arm
    memory['jaws_blocked'] = result.jaws_blocked
    memory['constraint_at_close'] = result.grasp_constraint
    return result
    if False:
        anchor = None
        clip = None
        g = None
        lateral = None
        lifting = None
        target = None
        tolerance = None
        u = None
import json
hs_policy = {'kind': 'learned', 'models': {'contact_chain_carry_v1': {'scope': 'psm', 'coefficients': [0.23213088111835345, -0.15112401499179742, 0.10994751945417952, -0.06774663775823558, -0.04329975864013926, -0.08498281783844122, -0.1511240149917974, 0.0, 1.1606544072911845e-07, 2.3213088145875015e-07, 0.0, 0.0, 2.9016360182255853e-08, 0.0, 0.0, 0.0, 0.012425904553154482], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 7.8591999999999995, 7.85915726779914, 0.0025999999999992696, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}, 'contact_chain_v1': {'scope': 'psm', 'coefficients': [-0.029999128112406893, 0.0, -2.7076973167498346e-08, -8.435976719929929e-08, -7.498565793089178e-08, 7.498543185464802e-08, 0.0, 0.0, -1.499956405806111e-08, -2.9999128116122206e-08, 0.0, 0.0, -1.124967304449785e-08, -2.99991281161222e-08, 0.0, 0.0, -7.199790748610623e-09], 'lower': [0.0, 0.82, 4.0104, 2.4998058324597916, -2.5, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'upper': [0.0, 0.86, 5.1358, 2.5000042319964177, -2.4997999999999987, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 2, 'scene_clusters': 2}}, 'threshold': 0.0}
hs_version_scopes = {'contact_chain_v1': 'psm', 'contact_chain_carry_v1': 'psm'}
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
    if selected == 'contact_chain_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'contact_chain_carry_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'contact_chain_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 7, 'has_grip': False, 'has_both': False, 'key': '3c5c4a0d6b2d7be7eecd88221e4e6b0f71d2671cab0717fd90ab461bd253165a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
s = robo.state()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
goal = np.array(s.place_point)
print('Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.')
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=0.8 * u, arg7=12, arg2=0, arg4=None, arg5=None))