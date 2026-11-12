def hs_guard_0_move_to(method, args, memory, features, group):
    return True

def hs_version_0_move_to(method, args, memory, features, group, original):
    result = original(args)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    p = args['xyz']
    g = s.grasp_point
    clip = args.get('step_clip')
    if clip is None:
        clip = 0.4 * u
    if g is not None and (not s.holding) and (args['gripper'] > 0):
        distance = float(np.linalg.norm(np.array(p) - np.array(s.tip_pos)))
        contact_distance = float(np.linalg.norm(np.array(p) - np.array(g)))
        if p[2] >= g[2] + u and distance > 2 * u:
            values['step_clip'] = u
        elif contact_distance <= 0.1 * u:
            values['step_clip'] = min(clip, 0.3 * u)
            tolerance = args.get('tol')
            if tolerance is None:
                tolerance = 0.02 * u
            values['tol'] = min(tolerance, 0.02 * u)
    if memory.get('pending_lift', False) and memory.get('closed_arm', -1) == arm:
        origin = memory['close_tip']
        lateral = float(np.linalg.norm(np.array(p[:2]) - np.array(origin[:2])))
        if g is not None and p[2] > origin[2] + 0.25 * u and (lateral <= 0.1 * u):
            values['gripper'] = -1.0
            values['step_clip'] = min(clip, 0.4 * u)
        memory['pending_lift'] = False
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    result = original(args)
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return True

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args.get('close', True):
        s = robo.state(arm=arm)
        if s.grasp_point is not None and (not s.holding):
            values['steps'] = max(4, args.get('steps', 4))
        result = original(values)
        memory['closed_arm'] = arm
        memory['close_tip'] = s.tip_pos
        memory['pending_lift'] = not result.terminated and (not result.truncated)
    else:
        result = original(values)
        if memory.get('closed_arm', -1) == arm:
            memory['pending_lift'] = False
    return result
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    p = args['xyz']
    g = s.grasp_point
    clip = args.get('step_clip')
    if clip is None:
        clip = 0.4 * u
    if g is not None and (not s.holding) and (args['gripper'] > 0):
        distance = float(np.linalg.norm(np.array(p) - np.array(s.tip_pos)))
        contact_distance = float(np.linalg.norm(np.array(p) - np.array(g)))
        if p[2] >= g[2] + u and distance > 2 * u:
            values['step_clip'] = u
        elif contact_distance <= 0.1 * u:
            values['step_clip'] = min(clip, 0.3 * u)
            tolerance = args.get('tol')
            if tolerance is None:
                tolerance = 0.02 * u
            values['tol'] = min(tolerance, 0.02 * u)
    if memory.get('pending_lift', False) and memory.get('closed_arm', -1) == arm:
        origin = memory['close_tip']
        lateral = float(np.linalg.norm(np.array(p[:2]) - np.array(origin[:2])))
        if g is not None and p[2] > origin[2] + 0.25 * u and (lateral <= 0.1 * u):
            values['gripper'] = -1.0
            values['step_clip'] = min(clip, 0.4 * u)
        memory['pending_lift'] = False
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'chain_contact_conditioned': {'scope': 'psm', 'coefficients': [-0.009999895600663927, -1.0433772519289426e-08, -4.149699321659504e-09, -9.032420315727836e-09, -9.851218639013835e-09, -9.48795495732125e-09, -1.0433772519289431e-08, 0.0, -4.9999478007911e-09, -9.999895601582193e-09, 0.0, 0.0, -1.2499869501977741e-09, 0.0, 0.0, 0.0, -1.4624232448245102e-09], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 7.8591999999999995, 7.85915726779914, 0.0025999999999992696, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}, 'chain_native_reference': {'scope': 'psm', 'coefficients': [0.0, 0.0, 0.0, -0.0, -0.0, -0.0, -0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 7.8591999999999995, 7.85915726779914, 0.0025999999999992696, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'chain_native_reference': 'psm', 'chain_contact_conditioned': 'psm'}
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
    if selected == 'chain_native_reference' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'chain_contact_conditioned' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'chain_native_reference' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'chain_contact_conditioned' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_1_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s = robo.state()
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 6, 'has_grip': False, 'has_both': False, 'key': '857985b4b9879f7392b6e2492bf1785dcc003108a51c317738e6dc7af3ca99ce'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
goal = np.array(s.place_point)
print('Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.')
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=0.8 * u, arg7=12, arg2=0, arg4=None, arg5=None))