def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    landing = False
    rebased = False
    if args['gripper'] > 0 and (not s.holding):
        memory['pending_lift'] = False
        memory['landing_reached'] = False
        if g is not None:
            dx = args['xyz'][0] - g[0]
            dy = args['xyz'][1] - g[1]
            nearby = dx * dx + dy * dy <= (0.75 * u) ** 2
            landing = nearby and abs(args['xyz'][2] - g[2]) <= 0.35 * u
            if landing:
                values['xyz'] = [g[0], g[1], g[2]]
                values['tol'] = min(args['tol'] if args.get('tol') is not None else 0.02 * u, 0.02 * u)
                values['step_clip'] = min(args['step_clip'] if args.get('step_clip') is not None else 0.4 * u, 0.4 * u)
                memory['source_landing'] = [args['xyz'][0], args['xyz'][1], args['xyz'][2]]
                memory['live_landing'] = [g[0], g[1], g[2]]
                memory['landing_arm'] = arm
            yaw_known = args.get('target_yaw') is not None or (memory.get('mode_arm', -1) == arm and memory.get('mode') == 'yaw')
            if nearby and args['xyz'][2] >= g[2] - 0.35 * u and yaw_known and (args.get('target_pitch') is None) and (s.object_yaw is not None):
                values['target_yaw'] = s.tip_euler[2] + (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    elif args['gripper'] < 0 and memory.get('pending_lift', False) and (memory.get('closed_arm', -1) == arm):
        old = memory['source_landing']
        live = memory['live_landing']
        dx = args['xyz'][0] - old[0]
        dy = args['xyz'][1] - old[1]
        if dx * dx + dy * dy <= (0.75 * u) ** 2 and args['xyz'][2] > old[2] + 0.3 * u:
            values['xyz'] = [s.tip_pos[0], s.tip_pos[1], live[2] + args['xyz'][2] - old[2]]
            rebased = True
        memory['pending_lift'] = False
    result = original(values)
    memory['mode'] = result.rot_kind
    memory['mode_arm'] = arm
    if landing:
        memory['landing_reached'] = result.reached
    if rebased:
        memory['lift_reached'] = result.reached
    return result
    if False:
        donor_holding = None
        other = None

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group.get('has_grip', False) and (args.get('gripper', -1) > 0 or False)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    g = s.grasp_point
    clear = g is None or (s.tip_pos[2] >= g[2] + 0.8 * u and args['xyz'][2] >= g[2] + 0.8 * u)
    distance2 = sum([(args['xyz'][i] - s.tip_pos[i]) ** 2 for i in range(3)])
    if not s.holding and clear and (distance2 > u * u):
        speed = args['step_clip'] if args.get('step_clip') is not None else 0.4 * u
        values['step_clip'] = min(u, max(speed, 0.8 * u))
        if args.get('target_yaw') is not None and args.get('target_pitch') is None:
            values['target_yaw'] = s.tip_euler[2] + (args['target_yaw'] - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    result = original(values)
    return result
    if False:
        a = None
        b = None
        clear0 = None
        clear1 = None

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and False

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return not group.get('has_grip', False) and (args.get('gripper0', -1) > 0 and args.get('gripper1', -1) > 0)

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    a = robo.state(arm=0)
    b = robo.state(arm=1)
    u = 0.01 * a.world_scale
    clear0 = a.grasp_point is None or (a.tip_pos[2] >= a.grasp_point[2] + 0.8 * u and args['xyz0'][2] >= a.grasp_point[2] + 0.8 * u)
    clear1 = b.grasp_point is None or (b.tip_pos[2] >= b.grasp_point[2] + 0.8 * u and args['xyz1'][2] >= b.grasp_point[2] + 0.8 * u)
    if not a.holding and (not b.holding) and clear0 and clear1:
        values['step_clip'] = u
    result = original(values)
    return result
    if False:
        clear = None
        distance2 = None
        g = None
        s = None
        speed = None

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    if args.get('close', True):
        donor_holding = False
        if s.n_arms == 2:
            other = robo.state(arm=1 - arm)
            donor_holding = other.holding
        if not s.holding and (not donor_holding):
            values['steps'] = min(s.steps_left, max(4, args.get('steps', 4)))
        memory['closed_arm'] = arm
        memory['pending_lift'] = memory.get('landing_arm', -1) == arm and memory.get('landing_reached', False)
    else:
        memory['pending_lift'] = False
    result = original(values)
    return result
    if False:
        dx = None
        dy = None
        g = None
        landing = None
        live = None
        nearby = None
        old = None
        rebased = None
        u = None
        yaw_known = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return not group.get('has_grip', False) and False
import json
hs_policy = {'kind': 'learned', 'models': {'empty_clearance_transit_v2': {'scope': 'psm', 'coefficients': [-0.0028815659879385933, 0.0034090947599448394, 7.958714692092141e-05, -0.00019427720546203898, -0.0006982484127605596, -0.00309290684706913, 0.005034741410380213, 0.0, -0.002226038601263506, -2.8815659827229755e-09, 0.0, -0.0019456497266918838, -0.0001516868543416524, 0.0, -0.0019456497266918838, 0.0, 0.0011149274776220332], 'lower': [0.0, 0.28, 1.0662, 0.6937999999999978, -1.2400000000000055, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.04], 'upper': [1.0, 1.0, 9.072, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.25, 0.0, 1.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 16, 'scene_clusters': 8}, 'live_contact_rebase_v2': {'scope': 'psm', 'coefficients': [-0.005343705578432545, 0.0012035052249951873, -0.0034624049299831054, -0.0027139621516219445, -0.0010237102925754226, -0.0011531186999183844, 0.0, 0.0, -0.004169412191372876, -0.007191010952533687, 0.007191005608828106, 0.0, -0.0017977534060966247, -5.3437055409926485e-09, 0.0, 0.0, 0.0007657741163972875], 'lower': [0.0, 0.2, 2.6376, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.9, 9.0722, 2.5096438153650404, 0.388200000000003, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'live_contact_rebase_v2': 'psm', 'empty_clearance_transit_v2': 'psm'}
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
    if selected == 'live_contact_rebase_v2' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'empty_clearance_transit_v2' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'live_contact_rebase_v2' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    if selected == 'empty_clearance_transit_v2' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'live_contact_rebase_v2' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'empty_clearance_transit_v2' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        pass
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)