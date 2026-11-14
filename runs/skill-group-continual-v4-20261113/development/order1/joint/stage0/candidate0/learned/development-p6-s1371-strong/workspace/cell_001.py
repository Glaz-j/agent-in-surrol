def hs_guard_0_move_to(method, args, memory, features, group):
    return group['has_grip'] and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    target = np.array(args['xyz'], dtype=float)
    final_approach = args['gripper'] > 0 and (not s.holding) and (g is not None) and (np.linalg.norm(target - np.array(g)) <= 0.6 * u)
    lift = args['gripper'] < 0 and memory.get('closed_arm', -1) == arm and (memory.get('contact_arm', -1) == arm) and (target[2] > s.tip_pos[2] + 0.5 * u) and (np.linalg.norm(target[:2] - np.array(s.tip_pos[:2])) <= 0.25 * u)
    if lift:
        target[2] = min(target[2], memory['contact_z'] + 3.5 * u)
        values['xyz'] = target.tolist()
        if not memory.get('closure_empty', False):
            clip = args.get('step_clip')
            values['step_clip'] = min(0.5 * u, max(0.4 * u, 0.4 * u if clip is None else clip))
        memory['closed_arm'] = -1
    result = original(values)
    if final_approach and (not result.terminated) and (not result.truncated):
        live = robo.state(arm=arm)
        gp = live.grasp_point
        if gp is not None:
            residual = float(np.linalg.norm(np.array(gp) - np.array(live.tip_pos)))
            drift = float(np.linalg.norm(np.array(gp) - target))
            if result.reached and result.angle_reached and (not live.holding) and (live.steps_left >= 28) and (0.04 * u < residual <= 0.5 * u) and (drift > 0.04 * u):
                correction = dict(args)
                correction['xyz'] = list(gp)
                correction['step_clip'] = 0.3 * u
                correction['tol'] = 0.02 * u
                correction['max_steps'] = min(args['max_steps'], 3)
                result = original(correction)
                if not result.terminated and (not result.truncated):
                    live = robo.state(arm=arm)
                    gp = live.grasp_point
            if gp is not None:
                memory['contact_arm'] = arm
                memory['contact_z'] = gp[2]
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group['has_grip'] and True and (args['gripper'] > 0)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    target = np.array(args['xyz'], dtype=float)
    distance = float(np.linalg.norm(target - np.array(s.tip_pos)))
    clear = target[2] >= s.tip_pos[2]
    if s.grasp_point is not None:
        clear = clear and target[2] >= s.grasp_point[2] + u
    if not s.holding and clear and (distance > 2 * u):
        values['step_clip'] = u
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group['has_grip'] and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    result = original(values)
    if args['close']:
        memory['closed_arm'] = arm
        memory['closure_empty'] = result.jaw_opening_final < 0.04 and (not result.grasp_constraint)
    else:
        memory['closed_arm'] = -1
    return result
    if False:
        clip = None
        correction = None
        drift = None
        final_approach = None
        g = None
        gp = None
        lift = None
        live = None
        residual = None
        s = None
        target = None
        u = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return not group['has_grip'] and False and (args['gripper'] > 0)
import json
hs_policy = {'kind': 'learned', 'models': {'contact_chain_live_recheck_v1': {'scope': 'psm', 'coefficients': [-0.0016543984819612162, 0.0005353615735261423, -0.0009982321575504507, -0.0004614445979989337, -0.0044909968056205335, 0.004481742513150403, 0.0, 0.0, -8.271992398781874e-10, -0.0017926970052601645, 0.0017926953508616852, 0.0, -0.0004481744581148556, -1.654398478954826e-09, 0.0, 0.0, -0.00020687033345439244], 'lower': [0.0, 0.2, 3.1724, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.12], 'upper': [1.0, 0.84, 7.3766, 2.5096438153650404, 0.0, 0.0, 0.0, 0.5, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}, 'empty_high_transit_v1': {'scope': 'psm', 'coefficients': [-0.0031768946788804293, 0.00044101125625050014, -0.0009857174477618847, 0.0015483344635946162, -0.001609640377620387, 0.0013982091389983086, 0.0016294123498375966, 0.0, -1.5884473375456486e-09, -3.1768946750861132e-09, 0.0, 0.0, -3.9711183438613484e-10, 0.0, 0.0, 0.0, -0.00010658955884470232], 'lower': [0.0, 0.28, 1.0662, 1.0966004741928563, -1.2400000000000055, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 8.0526, 9.773931796365266, 1.0968, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'contact_chain_live_recheck_v1': 'psm', 'empty_high_transit_v1': 'psm'}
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
    if selected == 'contact_chain_live_recheck_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'empty_high_transit_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'contact_chain_live_recheck_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'empty_high_transit_v1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
        pass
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