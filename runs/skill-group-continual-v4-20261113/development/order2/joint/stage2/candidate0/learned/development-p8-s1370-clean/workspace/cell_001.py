def hs_guard_0_move_to(method, args, memory, features, group):
    return features['arm_count'] == 0.5 and group['has_grip'] and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    if args['gripper'] >= 0 and (not s.holding) and (s.grasp_point is not None):
        gap = float(np.linalg.norm(np.array(args['xyz']) - np.array(s.grasp_point)))
        if gap <= 0.2 * u:
            values['xyz'] = list(s.grasp_point)
            if args.get('target_yaw') is not None:
                values['target_yaw'] = s.object_yaw
    result = original(values)
    memory['rot_kind'] = result.rot_kind
    anchor = memory.get('anchor')
    if args['gripper'] < 0 and memory.get('closed', False) and (anchor is not None) and (not memory.get('retried', False)) and (not result.terminated) and (not result.truncated):
        upward = args['xyz'][2] > anchor[2] + 0.5 * u
        vertical = abs(args['xyz'][0] - anchor[0]) + abs(args['xyz'][1] - anchor[1]) <= 0.5 * u
        if upward and vertical:
            after = robo.state(arm=arm)
            memory['lift_holding'] = after.holding
            if not after.holding and after.grasp_point is not None:
                g = list(after.grasp_point)
                down = float(np.linalg.norm(np.array(after.tip_pos) - np.array(g)))
                up = float(np.linalg.norm(np.array(values['xyz']) - np.array(g)))
                delivery = float(np.linalg.norm(np.array(values['xyz']) - np.array(after.desired_goal)))
                need = int(math.ceil(down / (0.5 * u))) + int(math.ceil(up / (0.4 * u))) + int(math.ceil(delivery / (0.4 * u))) + 12
                if after.steps_left >= max(20, need) and down <= 4.0 * u:
                    memory['retried'] = True
                    opened = robo.set_gripper(False, arm=arm, steps=1)
                    if not opened.terminated and (not opened.truncated):
                        fresh = robo.state(arm=arm)
                        if fresh.grasp_point is not None:
                            yaw = fresh.object_yaw if result.rot_kind == 'yaw' else None
                            descent = robo.move_to(list(fresh.grasp_point), 1.0, arm=arm, target_yaw=yaw, step_clip=0.5 * u, max_steps=10)
                            if not descent.terminated and (not descent.truncated) and descent.reached:
                                closed = robo.set_gripper(True, arm=arm, steps=4)
                                if not closed.terminated and (not closed.truncated):
                                    result = original(values)
    return result
    if False:
        correction = None

def hs_guard_1_move_to(method, args, memory, features, group):
    return features['arm_count'] == 1.0 and True

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    peer = robo.state(arm=1 - arm)
    u = 0.01 * s.world_scale
    if not s.holding and peer.holding and (s.grasp_point is not None):
        g = list(s.grasp_point)
        kind = memory.get('rot_kind')
        if args.get('target_pitch') is not None:
            kind = 'pitch'
            memory['pitch'] = args['target_pitch']
        elif args.get('target_yaw') is not None:
            kind = 'yaw'
        if kind == 'pitch':
            g[0] += 0.0008 * s.world_scale
        if args['gripper'] >= 0:
            horizontal = abs(args['xyz'][0] - g[0]) + abs(args['xyz'][1] - g[1])
            dz = args['xyz'][2] - s.grasp_point[2]
            if horizontal <= 0.6 * u and -0.2 * u <= dz <= 0.6 * u:
                values['xyz'] = [g[0], g[1], g[2] + (dz if dz > 0.08 * u else 0.0)]
                if kind == 'yaw':
                    values['target_yaw'] = s.object_yaw
                memory['receiver'] = arm
    result = original(values)
    memory['rot_kind'] = result.rot_kind
    memory['approach_reached'] = result.reached
    return result
    if False:
        gap = None

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return features['arm_count'] == 0.5 and group['has_grip'] and False

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return features['arm_count'] == 1.0 and False

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return features['arm_count'] == 0.5 and group['has_grip'] and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    if args['close'] and (not s.holding) and (s.grasp_point is not None):
        g = list(s.grasp_point)
        gap = float(np.linalg.norm(np.array(s.tip_pos) - np.array(g)))
        if 0.04 * u < gap <= 0.75 * u and s.steps_left >= 10:
            yaw = s.object_yaw if memory.get('rot_kind') == 'yaw' else None
            correction = robo.move_to(g, 1.0, arm=arm, target_yaw=yaw, step_clip=0.3 * u, max_steps=4)
            if correction.terminated or correction.truncated:
                result = robo.set_gripper
            memory['correction_reached'] = correction.reached
        memory['anchor'] = g
        memory['closed'] = True
        values['steps'] = min(20, max(4, args['steps']))
    elif not args['close']:
        memory['closed'] = False
    result = original(values)
    return result
    if False:
        after = None
        anchor = None
        closed = None
        delivery = None
        descent = None
        down = None
        fresh = None
        need = None
        opened = None
        up = None
        upward = None
        vertical = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return features['arm_count'] == 1.0 and args['close']

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    peer = robo.state(arm=1 - arm)
    u = 0.01 * s.world_scale
    if not s.holding and peer.holding and (s.grasp_point is not None):
        g = list(s.grasp_point)
        kind = memory.get('rot_kind')
        if kind == 'pitch':
            g[0] += 0.0008 * s.world_scale
        gap = float(np.linalg.norm(np.array(s.tip_pos) - np.array(g)))
        if gap <= 0.75 * u:
            values['steps'] = min(20, max(4, args['steps']))
            memory['receiver'] = arm
    result = original(values)
    memory['receiver_blocked'] = result.jaws_blocked
    return result
    if False:
        dz = None
        horizontal = None
import json
hs_policy = {'kind': 'learned', 'models': {'contact_lift_repair_s2': {'scope': 'psm', 'coefficients': [-0.7057204797149024, -0.31009603228924415, -0.084923074459596, 0.03511257146032986, -0.034113437800686465, -0.03592773571697003, 0.0, 0.0, 0.01515938039416251, -0.1368326091460882, 0.13683190342560858, 0.0, -0.03420824050158216, -7.057204789953969e-07, 0.0, 0.0, -0.010575281648462812], 'lower': [0.0, 0.2, 2.6376, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.9, 9.0722, 2.5096438153650404, 0.388200000000003, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 16, 'scene_clusters': 10}, 'live_receiver_contact_s2': {'scope': 'psm', 'coefficients': [-0.6326102502842375, -0.2604738285560109, -0.043581912851070354, 0.029663298273263104, -0.02889077361814123, 0.018583442074995675, 0.03406521734958384, 0.0, -0.002851216119872702, -0.11395850447186989, 0.1139578718616205, 0.0, -0.025284273318702487, 0.012821094891934618, 0.0, 0.0, 0.030730044445128828], 'lower': [0.0, 0.2, 1.0662, 0.0, -5.788400000000005, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 22, 'scene_clusters': 12}}, 'threshold': 0.0}
hs_version_scopes = {'contact_lift_repair_s2': 'psm', 'live_receiver_contact_s2': 'psm'}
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
    if selected == 'contact_lift_repair_s2' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'live_receiver_contact_s2' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'contact_lift_repair_s2' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    if selected == 'live_receiver_contact_s2' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'contact_lift_repair_s2' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'live_receiver_contact_s2' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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