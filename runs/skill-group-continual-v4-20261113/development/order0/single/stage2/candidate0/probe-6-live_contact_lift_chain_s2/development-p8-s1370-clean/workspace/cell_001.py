def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    target = list(args['xyz'])
    contact = False
    lift = False
    if args['gripper'] > 0 and (not s.holding) and (s.grasp_point is not None) and (args.get('target_pitch') is None):
        g = s.grasp_point
        lateral = math.hypot(target[0] - g[0], target[1] - g[1])
        if lateral <= 0.7 * u and abs(target[2] - g[2]) <= 0.25 * u and (target[2] <= s.tip_pos[2] + 0.1 * u):
            contact = True
            values['xyz'] = list(g)
            values['tol'] = min(args.get('tol') or 0.02 * u, 0.02 * u)
            clip = min(args.get('step_clip') or 0.4 * u, 0.4 * u)
            values['step_clip'] = clip
            distance = float(np.linalg.norm(np.array(g) - np.array(s.tip_pos)))
            needed = int(math.ceil(distance / clip)) + 2
            values['max_steps'] = min(max(args.get('max_steps', 40), needed), max(1, s.steps_left - 8))
    if args['gripper'] < 0 and memory.get('closed_arm', -1) == arm and (memory.get('contact_arm', -1) == arm):
        g = memory['contact_point']
        if target[2] > g[2] + 0.5 * u and math.hypot(target[0] - g[0], target[1] - g[1]) <= 0.4 * u:
            lift = True
            values['xyz'] = [g[0], g[1], min(target[2], g[2] + 3.5 * u)]
            values['step_clip'] = min(args.get('step_clip') or 0.4 * u, 0.4 * u)
        memory['closed_arm'] = -1
    result = original(values)
    if contact and result.rot_kind == 'yaw':
        memory['contact_arm'] = arm
        memory['contact_point'] = list(values['xyz'])
        memory['contact_reached'] = result.reached
    if lift and (not result.terminated) and (not result.truncated):
        after = robo.state(arm=arm)
        memory['lift_holding'] = after.holding
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    target = list(args['xyz'])
    contact = False
    if args['gripper'] > 0 and (not s.holding) and (s.grasp_point is not None) and (args.get('target_pitch') is None):
        g = s.grasp_point
        contact = math.hypot(target[0] - g[0], target[1] - g[1]) <= 0.5 * u and abs(target[2] - g[2]) <= 0.25 * u
    probe = False
    if args['gripper'] < 0 and memory.get('closed_arm', -1) == arm and (memory.get('contact_arm', -1) == arm):
        g = memory['contact_point']
        probe = not s.holding and target[2] >= g[2] + 2 * u and (math.hypot(target[0] - g[0], target[1] - g[1]) <= 0.3 * u) and (s.steps_left >= 28)
        memory['closed_arm'] = -1
        if probe:
            values['xyz'] = [g[0], g[1], g[2] + 1.0 * u]
            values['step_clip'] = 0.4 * u
            values['max_steps'] = min(args.get('max_steps', 40), 4)
    result = original(values)
    if contact and result.rot_kind == 'yaw' and result.reached:
        memory['contact_arm'] = arm
        memory['contact_point'] = list(args['xyz'])
    if not probe or result.terminated or result.truncated:
        return result
    after = robo.state(arm=arm)
    if after.holding:
        continuation = dict(args)
        continuation['max_steps'] = min(args.get('max_steps', 40), after.steps_left)
        result = original(continuation)
        return result
    g = after.grasp_point
    if memory.get('retried', False) or g is None or after.steps_left < 22:
        return result
    if math.hypot(after.tip_pos[0] - g[0], after.tip_pos[1] - g[1]) > 0.5 * u or after.tip_pos[2] < g[2] or after.tip_pos[2] - g[2] > 1.6 * u:
        return result
    memory['retried'] = True
    opened = robo.set_gripper(False, arm=arm, steps=2)
    if opened.terminated or opened.truncated:
        return result
    live = robo.state(arm=arm)
    if live.grasp_point is None:
        return result
    point = list(live.grasp_point)
    angle = live.object_yaw
    if angle is not None:
        angle = live.tip_euler[2] + (angle - live.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    result = robo.move_to(point, gripper=1, arm=arm, target_yaw=angle, step_clip=0.4 * u, max_steps=6)
    if result.terminated or result.truncated or (not result.reached):
        return result
    closed = robo.set_gripper(True, arm=arm, steps=4)
    if closed.terminated or closed.truncated:
        return result
    live = robo.state(arm=arm)
    continuation = dict(args)
    continuation['xyz'] = [point[0], point[1], min(target[2], point[2] + 3.5 * u)]
    continuation['gripper'] = -1
    continuation['step_clip'] = 0.4 * u
    continuation['max_steps'] = min(args.get('max_steps', 40), live.steps_left)
    result = original(continuation)
    return result

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and False

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and False

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args['close'] and memory.get('contact_arm', -1) == arm:
        s = robo.state(arm=arm)
        if not s.holding and memory.get('contact_reached', False):
            values['steps'] = min(max(args.get('steps', 4), 4), max(1, s.steps_left - 2))
        memory['closed_arm'] = arm
    elif not args['close']:
        memory['closed_arm'] = -1
    result = original(values)
    return result
    if False:
        after = None
        clip = None
        contact = None
        distance = None
        g = None
        lateral = None
        lift = None
        needed = None
        target = None
        u = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    result = original(values)
    if args['close'] and memory.get('contact_arm', -1) == arm:
        memory['closed_arm'] = arm
    elif not args['close']:
        memory['closed_arm'] = -1
    return result
    if False:
        after = None
        angle = None
        closed = None
        contact = None
        continuation = None
        g = None
        live = None
        opened = None
        point = None
        probe = None
        s = None
        target = None
        u = None
import json
hs_policy = {'kind': 'probe', 'index': 6, 'version': 'live_contact_lift_chain_s2'}
hs_version_scopes = {'live_contact_lift_chain_s2': 'psm', 'early_lift_one_reseat_s2': 'psm'}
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
    if selected == 'live_contact_lift_chain_s2' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'early_lift_one_reseat_s2' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'live_contact_lift_chain_s2' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    if selected == 'early_lift_one_reseat_s2' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': False}, sort_keys=True))
    return hs_native_move_to_both(args)

def hs_native_set_gripper(values):
    return robo.set_gripper(close=values['close'], arm=values['arm'], steps=values['steps'])

def hs_call_set_gripper(context, arg0, arg1, arg2):
    args = {'close': arg0, 'arm': arg1, 'steps': arg2}
    selected = hs_choose(context, 'set_gripper', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 'live_contact_lift_chain_s2' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'early_lift_one_reseat_s2' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_1_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)