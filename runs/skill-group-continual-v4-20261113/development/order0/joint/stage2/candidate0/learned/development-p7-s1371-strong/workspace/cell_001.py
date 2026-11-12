def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args.get('target_pitch') != None:
        result = original(values)
        return result
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    near = False
    if args['gripper'] >= 0 and (not s.holding) and (g != None):
        t = args['xyz']
        near = abs(t[2] - g[2]) <= 0.4 * u and np.linalg.norm(np.array(t[:2]) - np.array(g[:2])) <= u
        if near:
            values['xyz'] = list(g)
            values['tol'] = min(args.get('tol') or 0.02 * u, 0.02 * u)
            memory['contact_arm'] = arm
            memory['contact_base'] = list(g)
            memory['contact_reached'] = False
        if args.get('target_yaw') != None:
            yaw = args['target_yaw']
            values['target_yaw'] = s.tip_euler[2] + (yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    elif args['gripper'] < 0 and memory.get('closed_arm', -1) == arm and (memory.get('contact_arm', -1) == arm):
        base = memory['contact_base']
        t = args['xyz']
        if t[2] > s.tip_pos[2] and np.linalg.norm(np.array(t[:2]) - np.array(base[:2])) <= 0.25 * u:
            values['xyz'] = [t[0], t[1], min(t[2], base[2] + 3.5 * u)]
    result = original(values)
    if not near:
        return result
    memory['contact_reached'] = result.reached
    memory['rotation_kind'] = result.rot_kind
    if result.terminated or result.truncated or result.rot_kind != 'yaw':
        return result
    q = robo.state(arm=arm)
    if q.holding or q.grasp_point == None or q.object_yaw == None:
        return result
    error = (q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    if abs(error) <= 0.15 or q.steps_left < 14:
        return result
    repair = dict(args)
    repair['xyz'] = [q.grasp_point[0], q.grasp_point[1], max(q.tip_pos[2], q.grasp_point[2] + 0.8 * u)]
    repair['target_yaw'] = q.tip_euler[2] + error
    repair['step_clip'] = 0.5 * u
    repair['max_steps'] = 4
    repair['tol'] = 0.02 * u
    result = original(repair)
    if result.terminated or result.truncated:
        return result
    q = robo.state(arm=arm)
    if q.grasp_point == None:
        return result
    repair['xyz'] = list(q.grasp_point)
    repair['step_clip'] = 0.3 * u
    repair['max_steps'] = min(6, q.steps_left)
    if not result.angle_reached:
        repair['target_yaw'] = None
    result = original(repair)
    memory['contact_base'] = list(q.grasp_point)
    memory['contact_reached'] = result.reached
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group.get('has_grip', False) and True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    empty = not s.holding
    if s.n_arms == 2:
        other = robo.state(arm=1 - args.get('arm', 0))
        empty = empty and (not other.holding)
    far = s.grasp_point == None or np.linalg.norm(np.array(args['xyz']) - np.array(s.grasp_point)) > 1.5 * u
    distance = np.linalg.norm(np.array(args['xyz']) - np.array(s.tip_pos))
    if empty and args['gripper'] >= 0 and far and (distance > 2 * u):
        values['step_clip'] = min(u, max(args.get('step_clip') or 0.4 * u, 0.8 * u))
    if args['gripper'] >= 0 and args.get('target_yaw') != None:
        values['target_yaw'] = s.tip_euler[2] + (args['target_yaw'] - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    result = original(values)
    return result
    if False:
        far0 = None
        far1 = None
        s0 = None
        s1 = None

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and False

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return not group.get('has_grip', False) and True

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    s0 = robo.state(arm=0)
    s1 = robo.state(arm=1)
    u = 0.01 * s0.world_scale
    far0 = s0.grasp_point == None or np.linalg.norm(np.array(args['xyz0']) - np.array(s0.grasp_point)) > 1.5 * u
    far1 = s1.grasp_point == None or np.linalg.norm(np.array(args['xyz1']) - np.array(s1.grasp_point)) > 1.5 * u
    distance = max(np.linalg.norm(np.array(args['xyz0']) - np.array(s0.tip_pos)), np.linalg.norm(np.array(args['xyz1']) - np.array(s1.tip_pos)))
    if not s0.holding and (not s1.holding) and (args['gripper0'] >= 0) and (args['gripper1'] >= 0) and far0 and far1 and (distance > 2 * u):
        values['step_clip'] = u
    result = original(values)
    return result
    if False:
        empty = None
        far = None
        other = None
        s = None

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args.get('close', True) and memory.get('contact_arm', -1) == arm and memory.get('contact_reached', False):
        s = robo.state(arm=arm)
        if not s.terminated and (not s.truncated):
            values['steps'] = min(s.steps_left, max(4, args.get('steps', 4)))
    result = original(values)
    if args.get('close', True):
        memory['closed_arm'] = arm
        memory['jaws_blocked'] = result.jaws_blocked
    else:
        memory['closed_arm'] = -1
        memory['contact_reached'] = False
    return result
    if False:
        base = None
        error = None
        g = None
        near = None
        q = None
        repair = None
        t = None
        u = None
        yaw = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return not group.get('has_grip', False) and False
import json
hs_policy = {'kind': 'learned', 'models': {'contact_hover_realign_v3': {'scope': 'psm', 'coefficients': [-0.0032919879735495675, -4.834463848254916e-05, 0.0012785774829245115, -0.00020239993971308032, -0.009947847151336979, 0.010147601972833025, 0.0, 0.0, 0.0030128448738801607, -0.0009624652490779312, 0.0009624619570899264, 0.0, -0.00024061672376797695, -3.2919880494814526e-09, 0.0, 0.0, -0.0017339597277365591], 'lower': [0.0, 0.2, 2.6376, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.9, 9.0722, 2.5096438153650404, 0.388200000000003, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 16, 'scene_clusters': 10}, 'isolated_empty_traverse_v3': {'scope': 'psm', 'coefficients': [-0.11507262503559813, 0.03036431217386294, -0.10054842719952414, -0.014326122597006672, 0.022552662081242236, -0.01758928180448641, 0.04446775898200614, 0.0, 0.06582096610230581, -1.1507262486331213e-07, 0.0, 0.03621350159210007, 0.014406361210716898, 0.0, 0.03621350159210009, 0.0, -0.024090505409471778], 'lower': [0.0, 0.28, 1.0662, 0.6937999999999978, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.04], 'upper': [1.0, 1.0, 9.072, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.25, 0.0, 1.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 22, 'scene_clusters': 12}}, 'threshold': 0.0}
hs_version_scopes = {'contact_hover_realign_v3': 'psm', 'isolated_empty_traverse_v3': 'psm'}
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
    if selected == 'contact_hover_realign_v3' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'isolated_empty_traverse_v3' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'contact_hover_realign_v3' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    if selected == 'isolated_empty_traverse_v3' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'contact_hover_realign_v3' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'isolated_empty_traverse_v3' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        pass
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)