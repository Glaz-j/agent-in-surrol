def hs_guard_0_move_to(method, args, memory, features, group):
    return not features['holding']

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    near_contact = False
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    if args['gripper'] > 0 and (not s.holding) and (s.grasp_point is not None):
        g = np.array(s.grasp_point)
        target = np.array(args['xyz'], dtype=float)
        lateral = float(np.linalg.norm(target[:2] - g[:2]))
        height = float(target[2] - g[2])
        near_contact = lateral <= 0.6 * u and -0.2 * u <= height <= 0.35 * u
        yaw_available = args.get('target_pitch') is None and (s.n_arms == 1 or args.get('target_yaw') is not None or (memory.get('mode') == 'yaw' and memory.get('move_arm') == arm))
        if yaw_available and lateral <= 0.6 * u and (-0.2 * u <= height <= 4.5 * u):
            target[0] = g[0]
            target[1] = g[1]
            if near_contact:
                target[2] = g[2]
                clip = args.get('step_clip')
                values['step_clip'] = min(0.4 * u if clip is None else clip, 0.4 * u)
                tol = args.get('tol')
                values['tol'] = min(0.02 * u if tol is None else tol, 0.02 * u)
            values['xyz'] = target.tolist()
            if s.object_yaw is not None:
                error = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                values['target_yaw'] = s.tip_euler[2] + error
    elif args['gripper'] < 0 and memory.get('closed_arm') == arm:
        target = np.array(args['xyz'], dtype=float)
        if target[2] > s.tip_pos[2] and float(np.linalg.norm(target[:2] - np.array(s.tip_pos[:2]))) <= 0.3 * u:
            clip = args.get('step_clip')
            values['step_clip'] = min(0.4 * u if clip is None else clip, 0.4 * u)
    result = original(values)
    memory['mode'] = result.rot_kind
    memory['move_arm'] = arm
    if near_contact and result.rot_kind == 'yaw':
        memory['contact_arm'] = arm
        if values.get('target_yaw') is None and result.reached and result.angle_reached and (not result.terminated) and (not result.truncated):
            q = robo.state(arm=arm)
            if not q.holding and q.grasp_point is not None and (q.object_yaw is not None) and (q.steps_left >= 18):
                error = (q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                if abs(error) > 0.12 and float(np.linalg.norm(np.array(q.tip_pos) - np.array(q.grasp_point))) <= 0.6 * u:
                    values['xyz'] = list(q.grasp_point)
                    values['target_yaw'] = q.tip_euler[2] + error
                    values['step_clip'] = 0.3 * u
                    values['max_steps'] = min(4, args['max_steps'])
                    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return features['holding'] and args['gripper'] < 0 or False

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    cap = None
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    lateral = float(np.linalg.norm(np.array(args['xyz'][:2]) - np.array(s.tip_pos[:2])))
    if s.holding and lateral > 0.3 * u:
        cap = 0.5 * u if args.get('target_pitch') is not None else 0.7 * u
    if cap is not None:
        clip = args.get('step_clip')
        values['step_clip'] = min(0.4 * u if clip is None else clip, cap)
    result = original(values)
    return result

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return True

def hs_version_1_move_to_both(method, args, memory, features, group, original):
    values = dict(args)
    cap = None
    s0 = robo.state(arm=0)
    s1 = robo.state(arm=1)
    u = 0.01 * s0.world_scale
    lateral0 = float(np.linalg.norm(np.array(args['xyz0'][:2]) - np.array(s0.tip_pos[:2])))
    lateral1 = float(np.linalg.norm(np.array(args['xyz1'][:2]) - np.array(s1.tip_pos[:2])))
    if s0.holding and args['gripper0'] < 0 and (lateral0 > 0.3 * u) or (s1.holding and args['gripper1'] < 0 and (lateral1 > 0.3 * u)):
        cap = 0.5 * u
    if cap is not None:
        clip = args.get('step_clip')
        values['step_clip'] = min(0.4 * u if clip is None else clip, cap)
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return not features['holding']

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    near_contact = False
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    if args['close'] and memory.get('contact_arm') == arm and (memory.get('mode') == 'yaw'):
        values['steps'] = max(4, args['steps'])
    result = original(values)
    if args['close']:
        memory['closed_arm'] = arm
        memory['closure_blocked'] = result.jaws_blocked
    else:
        memory['closed_arm'] = -1
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'live_lateral_carry_cap_v1': {'scope': 'psm', 'coefficients': [-0.39127329907956365, -0.4106240081720621, 0.025629674655345828, 0.11851311751124731, -0.13992434889038713, -0.09829363801678745, 0.06614827454701165, 0.0, 0.012872295373035659, -3.912732987968925e-07, 0.0, 0.13333731490629283, -4.890916235221947e-08, 0.0, 0.1333373149062928, 0.0, 0.007561915141028308], 'lower': [0.0, 0.28, 1.0662, 1.0966004741928563, -1.2400000000000055, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.14], 'upper': [1.0, 1.0, 9.072, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.125, 0.0, 1.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 16, 'scene_clusters': 8}, 'live_yaw_contact_v1': {'scope': 'psm', 'coefficients': [-0.4134408716496008, -0.2974499508218907, -0.04142448727955888, -0.03277640378577761, -0.015589213649740417, -0.1421387135314507, 0.05014474541505523, 0.0, -0.06874262378916773, -0.10478356759486061, 0.10478315415398991, 0.0, 0.0034229603221504973, 0.11847520216302705, 0.0, 0.0, 0.040471755388521054], 'lower': [0.0, 0.2, 1.0662, 0.0, -1.9998000000000005, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 9.773931796365266, 1.0968, 1.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 16, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'live_yaw_contact_v1': 'psm', 'live_lateral_carry_cap_v1': 'psm'}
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
    if selected == 'live_yaw_contact_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'live_lateral_carry_cap_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'live_lateral_carry_cap_v1' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'live_yaw_contact_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)