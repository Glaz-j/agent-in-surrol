def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) >= 0 and (args.get('target_yaw') != None or args.get('target_pitch') != None)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    if not s.holding and s.grasp_point is not None:
        u = 0.01 * s.world_scale
        target = np.array(args['xyz'], dtype=float)
        grasp = np.array(s.grasp_point, dtype=float)
        lateral = np.linalg.norm(target[:2] - grasp[:2])
        if lateral <= 0.25 * u and target[2] >= grasp[2] + 1.0 * u:
            values['step_clip'] = 1.0 * u
        elif np.linalg.norm(target - grasp) <= 0.25 * u:
            clip = args.get('step_clip')
            values['step_clip'] = 0.3 * u if clip is None else min(clip, 0.3 * u)
            tolerance = args.get('tol')
            values['tol'] = 0.02 * u if tolerance is None else min(tolerance, 0.02 * u)
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', 1) < 0

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    target = np.array(args['xyz'], dtype=float)
    tip = np.array(s.tip_pos, dtype=float)
    lateral = np.linalg.norm(target[:2] - tip[:2])
    upward = target[2] > tip[2] + 0.1 * u and lateral <= 0.25 * u
    near_grasp = False
    if s.grasp_point is not None:
        near_grasp = np.linalg.norm(tip - np.array(s.grasp_point)) <= 0.5 * u
    if upward and (s.holding or near_grasp):
        clip = args.get('step_clip')
        values['step_clip'] = 0.5 * u if clip is None else min(clip, 0.5 * u)
    elif s.holding and lateral > 0.25 * u:
        clip = args.get('step_clip')
        values['step_clip'] = 0.4 * u if clip is None else min(clip, 0.7 * u)
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'local_closed_motion_v1': {'scope': 'psm', 'coefficients': [-0.010433772526108642, -0.0016563237064428765, 0.0010783181060769083, 0.0005811360431574169, 0.0010217361241025007, 0.0004690043727149984, -0.0016563237064428763, 0.0, -5.216886264654414e-09, -1.0433772529303834e-08, 0.0, 0.0, -1.3042215661638335e-09, 0.0, 0.0, 0.0, 0.00012071448215023483], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 7.8591999999999995, 7.85915726779914, 0.0025999999999992696, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}, 'local_empty_motion_v1': {'scope': 'psm', 'coefficients': [-0.0012802880661989843, 0.0018527951103334789, -0.0011875138774054919, -0.0003490358348094006, -0.0008771596523452168, -0.001993551671357399, 0.0018527951103334786, 0.0, -6.401440314867369e-10, -1.2802880629783816e-09, 0.0, 0.0, -1.600360078714571e-10, 0.0, 0.0, 0.0, -0.00011880598422174216], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 7.8591999999999995, 7.85915726779914, 0.0025999999999992696, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'local_empty_motion_v1': 'psm', 'local_closed_motion_v1': 'psm'}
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
    if selected == 'local_empty_motion_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'local_closed_motion_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s = robo.state()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
goal = np.array(s.place_point)
print('Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.')
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'role_set', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 1, 'has_grip': False, 'has_both': False, 'key': '2847cbdc591a155ea506aa16a750d14e426e72cadf5e13ef2158aaa2cae9e03a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=0.8 * u, arg7=12, arg2=0, arg4=None, arg5=None))