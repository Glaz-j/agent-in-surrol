def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('target_yaw') != None and args.get('gripper', -1) > 0 or memory.get('local_yaw', False)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm)
    if not memory.get('local_yaw', False):
        if s.n_arms != 2 or s.holding or s.grasp_point == None:
            return original(values)
        other = robo.state(1 - arm)
        if not other.holding:
            return original(values)
        memory['local_yaw'] = True
        memory['receiver'] = arm
    if arm != memory['receiver'] or args['gripper'] <= 0 or s.grasp_point == None:
        return original(values)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    target = list(args['xyz'])
    target[0] = g[0]
    target[1] = g[1]
    if target[2] <= g[2] + 0.5 * u:
        target[2] = g[2]
    values['xyz'] = target
    if s.object_yaw != None:
        delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
        values['target_yaw'] = s.tip_euler[2] + delta
    result = original(values)
    if not result.terminated and (not result.truncated) and (not result.reached) and (result.final_dist <= 0.5 * u):
        current = robo.state(arm)
        if current.steps_left >= 18 and (not memory.get('continued', False)):
            memory['continued'] = True
            values['max_steps'] = 2
            if not result.angle_reached:
                values['target_yaw'] = None
            result = original(values)
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return True

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm)
    u = 0.01 * s.world_scale
    if args['close']:
        if not s.holding and s.grasp_point != None and (s.steps_left >= 8):
            error = float(np.linalg.norm(np.array(s.tip_pos) - np.array(s.grasp_point)))
            if error <= 0.3 * u:
                values['steps'] = max(args.get('steps', 4), 4)
    elif s.n_arms == 2 and s.holding and (s.steps_left >= 12):
        receiver = robo.state(1 - arm)
        if not receiver.holding and receiver.grasp_point != None and (0.05 < receiver.jaw_opening < 0.35):
            error = float(np.linalg.norm(np.array(receiver.tip_pos) - np.array(receiver.grasp_point)))
            if error <= 0.3 * u:
                values['steps'] = max(args.get('steps', 4), 3)
    return original(values)
import json
hs_policy = {'kind': 'learned', 'models': {'local_contact_dwell_v1': {'scope': 'psm', 'coefficients': [-0.011377435131144949, -0.003965658878597105, -0.0020986366051403862, -0.00031860954822832946, 0.0, 0.0, 0.0, 0.0022427367929988068, -1.137743513405796e-08, 0.0, -1.1377435134069016e-08, 0.0, -1.4221793917566768e-09, -1.1377435134042376e-08, 0.0, 0.0, 0.00047854785058500446], 'lower': [0.0, 0.2, 2.6376, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.82, 9.0722, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.12], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}, 'yaw_handoff_bounded_retry_v1': {'scope': 'psm', 'coefficients': [0.0, 0.0, 0.0, 0.0, -0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'lower': [0.0, 0.34, 3.2034, 0.11805812127931516, -1.9998000000000005, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 0.9, 9.0722, 5.013555804017742, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.25, 0.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'yaw_handoff_bounded_retry_v1': 'psm', 'local_contact_dwell_v1': 'psm'}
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
    if selected == 'yaw_handoff_bounded_retry_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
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
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': False}, sort_keys=True))
    return hs_native_move_to_both(args)

def hs_native_set_gripper(values):
    return robo.set_gripper(close=values['close'], arm=values['arm'], steps=values['steps'])

def hs_call_set_gripper(context, arg0, arg1, arg2):
    args = {'close': arg0, 'arm': arg1, 'steps': arg2}
    selected = hs_choose(context, 'set_gripper', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 'local_contact_dwell_v1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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