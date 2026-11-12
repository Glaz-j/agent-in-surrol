def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('target_yaw') != None or group.get('has_grip', False)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    if s.n_arms == 1 and s.grasp_point is not None:
        p = np.array(args['xyz'], dtype=float)
        g = np.array(s.grasp_point, dtype=float)
        if args['gripper'] > 0 and (not s.holding) and (np.linalg.norm(p[:2] - g[:2]) <= 0.2 * u):
            if abs(p[2] - g[2]) <= 0.2 * u:
                values['step_clip'] = 0.4 * u
                tol = args.get('tol')
                values['tol'] = min(tol if tol is not None else 0.02 * u, 0.02 * u)
            elif p[2] > g[2] + u:
                values['step_clip'] = u
        if args['gripper'] < 0 and memory.get('lift_pending', False) and (memory.get('close_arm') == arm):
            base = np.array(memory['close_point'], dtype=float)
            if np.linalg.norm(p[:2] - base[:2]) <= 0.2 * u and p[2] > base[2] + u:
                values['step_clip'] = 0.5 * u
                memory['lift_pending'] = False
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', 1) < 0 and (not group.get('has_grip', False))

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    complete = False
    if s.n_arms == 1 and s.holding and (s.place_point is not None):
        goal = np.array(s.desired_goal, dtype=float)
        place = np.array(s.place_point, dtype=float)
        target = np.array(args['xyz'], dtype=float)
        if np.linalg.norm(place - goal) <= 0.02 * u and np.linalg.norm(target[:2] - place[:2]) <= 0.2 * u and (target[2] > goal[2] + 0.2 * u):
            offset = np.array(s.tip_pos, dtype=float) - np.array(s.achieved_goal, dtype=float)
            target[0] = target[0] + offset[0]
            target[1] = target[1] + offset[1]
            values['xyz'] = target.tolist()
            complete = True
    result = original(values)
    if result.terminated or result.truncated or (not result.reached):
        return result
    if complete:
        after = robo.state(arm=arm)
        if after.holding and (not after.terminated) and (not after.truncated) and (after.steps_left >= 2) and (after.goal_dist > 0.02 * u):
            residual = np.array(after.desired_goal, dtype=float) - np.array(after.achieved_goal, dtype=float)
            destination = np.array(after.tip_pos, dtype=float) + residual
            result = robo.move_to(destination.tolist(), gripper=-1, arm=arm, target_yaw=args.get('target_yaw'), target_pitch=args.get('target_pitch'), tol=0.02 * u, step_clip=0.4 * u, max_steps=min(12, after.steps_left))
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return args.get('close', True) or False

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    if s.n_arms == 1 and s.grasp_point is not None:
        values['steps'] = max(4, args.get('steps', 4))
        memory['close_point'] = tuple(s.grasp_point)
        memory['close_arm'] = arm
        memory['lift_pending'] = True
    result = original(values)
    return result
    if False:
        base = None
        g = None
        p = None
        tol = None
import json
hs_policy = {'kind': 'learned', 'models': {'efficient_grasp_chain_v1': {'scope': 'psm', 'coefficients': [-0.0012802880661989843, 0.0018527951103334789, -0.0011875138774054919, -0.0003490358348094006, -0.0008771596523452168, -0.001993551671357399, 0.0018527951103334786, 0.0, -6.401440314867369e-10, -1.2802880629783816e-09, 0.0, 0.0, -1.600360078714571e-10, 0.0, 0.0, 0.0, -0.00011880598422174216], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 7.8591999999999995, 7.85915726779914, 0.0025999999999992696, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}, 'live_offset_goal_completion_v1': {'scope': 'psm', 'coefficients': [-0.010433772526108642, -0.0016563237064428765, 0.0010783181060769083, 0.0005811360431574169, 0.0010217361241025007, 0.0004690043727149984, -0.0016563237064428763, 0.0, -5.216886264654414e-09, -1.0433772529303834e-08, 0.0, 0.0, -1.3042215661638335e-09, 0.0, 0.0, 0.0, 0.00012071448215023483], 'lower': [0.0, 0.34, 2.2853999999999997, 2.2668269276678354, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 7.8591999999999995, 7.85915726779914, 0.0025999999999992696, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'efficient_grasp_chain_v1': 'psm', 'live_offset_goal_completion_v1': 'psm'}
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
    if selected == 'efficient_grasp_chain_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'live_offset_goal_completion_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'efficient_grasp_chain_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s = robo.state()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 3, 'has_grip': False, 'has_both': False, 'key': '0b52577398ad718270417bbf824ee0af6d3b1a6e3c97c340ef826f4e9e34840f'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
goal = np.array(s.place_point)
print('Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.')
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=0.8 * u, arg7=12, arg2=0, arg4=None, arg5=None))