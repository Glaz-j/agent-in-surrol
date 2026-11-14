def hs_guard_0_move_to(method, args, memory, features, group):
    return group['has_grip'] and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1 or s.grasp_point is None:
        return original(args)
    u = 0.01 * s.world_scale
    if args['gripper'] > 0:
        memory['yaw_requested'] = args.get('target_yaw') is not None
        return original(args)
    base = memory.get('base')
    if args['gripper'] < 0 and memory.get('closed', False) and (base is not None):
        memory['closed'] = False
        target = args['xyz']
        vertical = abs(target[0] - base[0]) < 0.5 * u and abs(target[1] - base[1]) < 0.5 * u and (0.5 * u < target[2] - base[2] <= 4 * u)
        if vertical and memory.get('air', False) and (not s.holding) and (s.steps_left >= 24):
            values = dict(args)
            values['xyz'] = list(s.grasp_point)
            values['gripper'] = 1.0
            values['tol'] = 0.02 * u
            values['step_clip'] = 0.3 * u
            values['max_steps'] = min(3, args['max_steps'])
            if memory.get('yaw_requested', False) and args.get('target_pitch') is None:
                values['target_yaw'] = s.object_yaw
            result = original(values)
            if result.terminated or result.truncated:
                return result
            if result.reached:
                grip_result = robo.set_gripper(True, arm=args.get('arm', 0), steps=4)
                if grip_result.terminated or grip_result.truncated:
                    return result
    return original(args)

def hs_guard_1_move_to(method, args, memory, features, group):
    return group['has_grip'] and True

def hs_version_1_move_to(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1 or s.grasp_point is None:
        return original(args)
    u = 0.01 * s.world_scale
    base = memory.get('base')
    if args['gripper'] >= 0 or not memory.get('closed', False) or base is None:
        return original(args)
    memory['closed'] = False
    target = args['xyz']
    vertical = abs(target[0] - base[0]) < 0.5 * u and abs(target[1] - base[1]) < 0.5 * u and (1.2 * u < target[2] - base[2] <= 4 * u)
    if not vertical or s.holding or args['max_steps'] < 5 or (s.steps_left < 12):
        return original(args)
    values = dict(args)
    values['xyz'] = [base[0], base[1], base[2] + 0.8 * u]
    values['gripper'] = -1.0
    values['step_clip'] = 0.4 * u
    values['max_steps'] = min(4, args['max_steps'])
    result = original(values)
    if result.terminated or result.truncated:
        return result
    probe_steps = result.steps_used
    s = robo.state(arm=args.get('arm', 0))
    retried = False
    if result.reached and (not s.holding) and (s.grasp_point is not None) and (s.steps_left >= 26):
        values = dict(args)
        values['xyz'] = list(s.grasp_point)
        values['gripper'] = 1.0
        values['step_clip'] = 0.3 * u
        values['tol'] = 0.02 * u
        values['max_steps'] = 4
        result = original(values)
        if result.terminated or result.truncated:
            return result
        if result.reached:
            grip_result = robo.set_gripper(True, arm=args.get('arm', 0), steps=4)
            if grip_result.terminated or grip_result.truncated:
                return result
            retried = True
    values = dict(args)
    if not retried:
        values['max_steps'] = max(1, args['max_steps'] - probe_steps)
    return original(values)

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group['has_grip'] and False

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return group['has_grip'] and False

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group['has_grip'] and args['close']

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1 or s.grasp_point is None:
        return original(args)
    u = 0.01 * s.world_scale
    memory['base'] = s.grasp_point
    memory['closed'] = not s.holding
    result = original(args)
    memory['air'] = result.jaw_opening_final < 0.05 and (not result.grasp_constraint)
    return result
    if False:
        base = None
        grip_result = None
        target = None
        values = None
        vertical = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return group['has_grip'] and args['close']

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    s = robo.state(arm=args.get('arm', 0))
    if s.n_arms != 1 or s.grasp_point is None:
        return original(args)
    u = 0.01 * s.world_scale
    memory['base'] = s.grasp_point
    memory['closed'] = not s.holding
    return original(args)
    if False:
        base = None
        grip_result = None
        probe_steps = None
        result = None
        retried = None
        target = None
        values = None
        vertical = None
import json
hs_policy = {'kind': 'probe', 'index': 1, 'version': 's2_probe_then_confirm'}
hs_version_scopes = {'s2_air_before_lift': 'psm', 's2_probe_then_confirm': 'psm'}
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
    if selected == 's2_air_before_lift' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 's2_probe_then_confirm' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 's2_air_before_lift' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    if selected == 's2_probe_then_confirm' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 's2_air_before_lift' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 's2_probe_then_confirm' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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