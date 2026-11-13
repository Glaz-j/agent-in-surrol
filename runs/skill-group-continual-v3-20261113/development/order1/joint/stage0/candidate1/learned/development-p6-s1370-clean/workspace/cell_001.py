def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('gripper', 1) > 0 and args.get('target_yaw') != None and (args.get('target_pitch') == None) or (memory.get('yaw_cycle', False) and True)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    if args['gripper'] > 0 and args.get('target_yaw') != None and (args.get('target_pitch') == None) and (not s.holding) and (s.grasp_point != None):
        memory['yaw_cycle'] = True
        memory['contact_arm'] = arm
        near = float(np.linalg.norm(np.array(args['xyz']) - np.array(s.grasp_point))) <= 0.5 * u
        memory['at_contact'] = bool(near)
        memory['approach_yaw'] = args['target_yaw']
        if near:
            values['step_clip'] = 0.4 * u
            values['tol'] = min(args.get('tol') or 0.02 * u, 0.02 * u)
    elif args['gripper'] < 0 and memory.get('closed', False) and (arm == memory.get('contact_arm')):
        memory['closed'] = False
        target = np.array(args['xyz'])
        tip = np.array(s.tip_pos)
        vertical = float(np.linalg.norm(target[:2] - tip[:2])) <= 0.25 * u and target[2] > tip[2] + u
        if vertical and (not s.holding) and memory.get('empty_jaws', False) and memory.get('approach_reached', False) and memory.get('at_contact', False) and (not memory.get('retried', False)) and (s.grasp_point != None) and (s.place_point != None):
            g = np.array(s.grasp_point)
            near = float(np.linalg.norm(tip - g)) <= 0.6 * u
            approach_steps = max(1, int(math.ceil(float(np.linalg.norm(tip - g)) / (0.4 * u)))) + 1
            lift_speed = min(args.get('step_clip') or 0.4 * u, 0.4 * u)
            lift_steps = int(math.ceil(float(np.linalg.norm(target - g)) / lift_speed)) + 1
            delivery_steps = int(math.ceil(float(np.linalg.norm(np.array(s.place_point)[:2] - target[:2])) / (0.8 * u))) + 6
            needed = 1 + approach_steps + 4 + lift_steps + delivery_steps + 2
            if near and s.steps_left >= needed and (lift_steps <= args.get('max_steps', 40)):
                memory['retried'] = True
                opened = robo.set_gripper(False, arm=arm, steps=1)
                if opened.terminated or opened.truncated:
                    return memory['last_approach']
                live = robo.state(arm=arm)
                if live.grasp_point != None:
                    yaw = live.object_yaw
                    if yaw == None:
                        yaw = memory['approach_yaw']
                    correction = robo.move_to(list(live.grasp_point), gripper=1, arm=arm, target_yaw=yaw, tol=0.02 * u, step_clip=0.4 * u, max_steps=approach_steps)
                    if correction.terminated or correction.truncated:
                        return correction
                    closed = robo.set_gripper(True, arm=arm, steps=4)
                    if closed.terminated or closed.truncated:
                        return correction
        values['step_clip'] = min(args.get('step_clip') or 0.4 * u, 0.4 * u)
    result = original(values)
    if args['gripper'] > 0:
        memory['approach_reached'] = result.reached
        memory['last_approach'] = result
    elif args['gripper'] < 0 and (not result.terminated) and (not result.truncated):
        after = robo.state(arm=arm)
        memory['holding_after_move'] = after.holding
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) > 0 and args.get('target_yaw') == None and (args.get('target_pitch') == None)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    if not s.holding and s.grasp_point != None:
        u = 0.01 * s.world_scale
        g = np.array(s.grasp_point)
        target = np.array(args['xyz'])
        distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
        if float(np.linalg.norm(target - g)) <= 0.25 * u:
            values['step_clip'] = min(u, max(args.get('step_clip') or 0.4 * u, 0.4 * u))
            values['tol'] = min(args.get('tol') or 0.02 * u, 0.02 * u)
        elif target[2] >= g[2] + 2 * u and s.tip_pos[2] >= g[2] + u and (distance > 2 * u):
            values['step_clip'] = u
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return memory.get('yaw_cycle', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    result = original(values)
    if args.get('close', True) and args.get('arm', 0) == memory.get('contact_arm'):
        memory['closed'] = True
        memory['empty_jaws'] = result.jaw_opening_final <= 0.05 and (not result.jaws_blocked) and (not result.grasp_constraint)
    else:
        memory['closed'] = False
        memory['empty_jaws'] = False
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'unrotated_empty_speed_v1': {'scope': 'psm', 'coefficients': [-0.06151707358346431, 0.020416439113285792, -0.024763178329604823, 0.10182946467104027, -0.09850323569533603, -0.04319428575540565, 0.03360521431521636, 0.0, -3.075853668579491e-08, -6.151707337197113e-08, 0.0, 0.0, -7.689634171469117e-09, 0.0, 0.0, 0.0, 0.007843647083338677], 'lower': [0.0, 0.28, 1.0662, 1.0966004741928563, -1.2400000000000055, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 8.0526, 9.773931796365266, 1.0968, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}, 'yaw_empty_jaw_retry_v1': {'scope': 'psm', 'coefficients': [0.001887208715269622, -0.0006740601452379082, 0.0001481602921845738, -0.0007420623672334097, -0.0001341045276633054, 0.0015649478682746257, -0.0007502101595642765, 0.0, 9.436043576401924e-10, -0.0004932238129673767, 0.0004932257001760933, 0.0, 2.359010893894315e-10, 0.0004932257001760932, 0.0, 0.0, -0.00022844920793418068], 'lower': [0.0, 0.2, 1.0662, 0.0, -1.2400000000000055, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.12], 'upper': [1.0, 1.0, 7.376399999999999, 9.773931796365266, 1.0968, 1.0, 0.0, 0.5, 1.0, 1.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'yaw_empty_jaw_retry_v1': 'psm', 'unrotated_empty_speed_v1': 'psm'}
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
    if selected == 'yaw_empty_jaw_retry_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'unrotated_empty_speed_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'yaw_empty_jaw_retry_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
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
p = np.array(s.place_point)
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 3, 'has_grip': False, 'has_both': False, 'key': '0b52577398ad718270417bbf824ee0af6d3b1a6e3c97c340ef826f4e9e34840f'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
high = g[2] + 3.5 * u
print('Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.')
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=u, arg7=15, arg2=0, arg4=None, arg5=None))