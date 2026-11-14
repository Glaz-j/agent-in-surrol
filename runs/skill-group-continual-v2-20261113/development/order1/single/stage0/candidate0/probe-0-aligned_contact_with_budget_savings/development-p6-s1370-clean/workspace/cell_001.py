def hs_guard_0_move_to(method, args, memory, features, group):
    return True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    fixture = s.n_arms == 1 and s.place_point is not None and (abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u)
    if fixture and True and (args['gripper'] > 0) and (not s.holding) and (s.grasp_point is not None):
        target = np.array(args['xyz'])
        contact = np.array(s.grasp_point)
        if np.linalg.norm(target[:2] - contact[:2]) <= 0.5 * u and abs(target[2] - contact[2]) <= 0.25 * u:
            values['xyz'] = contact.tolist()
            values['step_clip'] = min(args['step_clip'] if args.get('step_clip') is not None else 0.4 * u, 0.3 * u)
            values['tol'] = min(args['tol'] if args.get('tol') is not None else 0.02 * u, 0.02 * u)
            if args.get('target_yaw') is not None and s.object_yaw is not None:
                values['target_yaw'] = s.object_yaw
            memory['contact'] = contact.tolist()
            memory['source_contact'] = target.tolist()
            memory['contact_arm'] = arm
    if args['gripper'] < 0 and memory.get('closed', False) and (memory.get('contact_arm', -1) == arm):
        target = np.array(args['xyz'])
        base = np.array(memory['source_contact'])
        if np.linalg.norm(target[:2] - base[:2]) <= 0.1 * u and target[2] > base[2] + 0.5 * u:
            values['xyz'] = (target + np.array(memory['contact']) - base).tolist()
            memory['closed'] = False
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    fixture = s.n_arms == 1 and s.place_point is not None and (abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u)
    if fixture and args['gripper'] > 0 and (not s.holding) and (s.grasp_point is not None):
        target = np.array(args['xyz'])
        contact = np.array(s.grasp_point)
        lateral = np.linalg.norm(target[:2] - contact[:2])
        if lateral <= 0.5 * u and args.get('target_yaw') is not None and (s.object_yaw is not None):
            values['target_yaw'] = s.object_yaw
        if lateral <= 0.5 * u and target[2] >= contact[2] + 2.0 * u and (s.tip_pos[2] >= contact[2] + u) and (np.linalg.norm(target - np.array(s.tip_pos)) > 2.0 * u):
            values['step_clip'] = u
        if lateral <= 0.5 * u and abs(target[2] - contact[2]) <= 0.25 * u:
            values['xyz'] = contact.tolist()
            memory['contact'] = contact.tolist()
            memory['source_contact'] = target.tolist()
            memory['contact_arm'] = arm
    if args['gripper'] < 0 and memory.get('closed', False) and (memory.get('contact_arm', -1) == arm):
        target = np.array(args['xyz'])
        base = np.array(memory['source_contact'])
        if np.linalg.norm(target[:2] - base[:2]) <= 0.1 * u and target[2] > base[2] + 0.5 * u:
            values['xyz'] = (target + np.array(memory['contact']) - base).tolist()
            memory['closed'] = False
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    fixture = s.n_arms == 1 and s.place_point is not None and (abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u)
    if fixture and False and (args['gripper'] > 0) and (not s.holding) and (s.grasp_point is not None):
        target = np.array(args['xyz'])
        contact = np.array(s.grasp_point)
        if np.linalg.norm(target[:2] - contact[:2]) <= 0.5 * u and abs(target[2] - contact[2]) <= 0.25 * u:
            values['xyz'] = contact.tolist()
            values['step_clip'] = min(args['step_clip'] if args.get('step_clip') is not None else 0.4 * u, 0.3 * u)
            values['tol'] = min(args['tol'] if args.get('tol') is not None else 0.02 * u, 0.02 * u)
            if args.get('target_yaw') is not None and s.object_yaw is not None:
                values['target_yaw'] = s.object_yaw
            memory['contact'] = contact.tolist()
            memory['source_contact'] = target.tolist()
            memory['contact_arm'] = arm
    if not args['close']:
        memory['closed'] = False
    elif fixture and memory.get('contact_arm', -1) == arm:
        values['steps'] = max(args['steps'], 5)
        memory['closed'] = True
    result = original(values)
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return True

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    fixture = s.n_arms == 1 and s.place_point is not None and (abs(s.place_point[0] - s.desired_goal[0]) + abs(s.place_point[1] - s.desired_goal[1]) > 0.02 * u)
    memory['closed'] = bool(args['close']) and memory.get('contact_arm', -1) == arm
    result = original(values)
    return result
import json
hs_policy = {'kind': 'probe', 'index': 0, 'version': 'aligned_contact_with_budget_savings'}
hs_version_scopes = {'anchored_fixture_contact': 'psm', 'aligned_contact_with_budget_savings': 'psm'}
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
    if selected == 'anchored_fixture_contact' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'aligned_contact_with_budget_savings' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'anchored_fixture_contact' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'aligned_contact_with_budget_savings' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 3, 'has_grip': False, 'has_both': False, 'key': '0b52577398ad718270417bbf824ee0af6d3b1a6e3c97c340ef826f4e9e34840f'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
high = g[2] + 3.5 * u
print('Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.')
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=u, arg7=15, arg2=0, arg4=None, arg5=None))