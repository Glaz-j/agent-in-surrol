def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and (args.get('gripper', 0) > 0 or False)

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    receiver = False
    if s.n_arms == 2 and (not s.holding) and (s.grasp_point is not None):
        donor = robo.state(arm=1 - arm)
        receiver = donor.holding
    kind = None
    if args.get('target_pitch') is not None:
        kind = 'pitch'
    elif args.get('target_yaw') is not None:
        kind = 'yaw'
    elif memory.get('observed_arm') == arm:
        kind = memory.get('rot_kind')
    if receiver:
        g = s.grasp_point
        p = args['xyz']
        near = abs(p[0] - g[0]) <= 1.5 * u and abs(p[1] - g[1]) <= 1.5 * u and (abs(p[2] - g[2]) <= 0.25 * u)
        if near and p[2] < s.tip_pos[2] - 0.02 * u:
            target = list(g)
            if kind == 'pitch':
                target[0] += 0.0008 * s.world_scale
            values['xyz'] = target
            if kind == 'yaw' and s.object_yaw is not None:
                yaw = s.object_yaw
                values['target_yaw'] = yaw + math.pi * round((s.tip_euler[2] - yaw) / math.pi)
            elif kind == 'pitch' and args.get('target_pitch') is None and (memory.get('pitch') is not None):
                values['target_pitch'] = memory['pitch']
    if values.get('target_yaw') is not None and values.get('target_pitch') is None and (not s.holding) and (s.grasp_point is not None):
        yaw = float(values['target_yaw'])
        values['target_yaw'] = yaw + math.pi * round((s.tip_euler[2] - yaw) / math.pi)
    result = original(values)
    memory['observed_arm'] = arm
    memory['rot_kind'] = result.rot_kind
    memory['pitch'] = values.get('target_pitch')
    memory['approach_reached'] = result.reached
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and (args.get('gripper', 0) > 0 or False)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args.get('target_yaw') is not None and args.get('target_pitch') is None:
        s = robo.state(arm=arm)
        if not s.holding and s.grasp_point is not None:
            yaw = float(args['target_yaw'])
            values['target_yaw'] = yaw + math.pi * round((s.tip_euler[2] - yaw) / math.pi)
    result = original(values)
    memory['observed_arm'] = arm
    memory['rot_kind'] = result.rot_kind
    memory['pitch'] = values.get('target_pitch')
    memory['approach_reached'] = result.reached
    return result
    if False:
        donor = None
        eligible = None
        empty = None
        hover = None
        motion = None
        pitch = None
        target = None
        u = None

def hs_guard_0_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and False

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return group.get('has_grip', False) and False

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and args.get('close', True)

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    receiver = False
    if s.n_arms == 2 and (not s.holding) and (s.grasp_point is not None):
        donor = robo.state(arm=1 - arm)
        receiver = donor.holding
    if receiver:
        values['steps'] = min(20, max(4, args.get('steps', 4)))
    result = original(values)
    memory['closed_arm'] = arm
    memory['contact_hint'] = result.jaws_blocked and result.jaw_opening_final > 0.05
    return result
    if False:
        g = None
        kind = None
        near = None
        p = None
        target = None
        yaw = None

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and args.get('close', True)

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    result = original(values)
    memory['closed_arm'] = arm
    empty = not result.jaws_blocked and result.jaw_opening_final < 0.05
    eligible = empty and (not result.terminated) and (not result.truncated) and (not memory.get('retried', False))
    if eligible and memory.get('observed_arm') == arm and (memory.get('rot_kind') in ('yaw', 'pitch')):
        s = robo.state(arm=arm)
        if s.n_arms == 2 and (not s.holding) and (s.grasp_point is not None) and (s.steps_left >= 14):
            donor = robo.state(arm=1 - arm)
            if donor.holding:
                memory['retried'] = True
                result = robo.set_gripper(False, arm=arm, steps=1)
                if result.terminated or result.truncated:
                    return result
                s = robo.state(arm=arm)
                donor = robo.state(arm=1 - arm)
                if not donor.holding or s.grasp_point is None:
                    return result
                u = 0.01 * s.world_scale
                target = list(s.grasp_point)
                yaw = None
                pitch = None
                if memory['rot_kind'] == 'pitch':
                    target[0] += 0.0008 * s.world_scale
                    pitch = memory.get('pitch')
                    if pitch is None:
                        pitch = s.tip_euler[1]
                elif s.object_yaw is not None:
                    yaw = s.object_yaw
                    yaw = yaw + math.pi * round((s.tip_euler[2] - yaw) / math.pi)
                hover = [target[0], target[1], max(s.tip_pos[2], target[2] + 0.5 * u)]
                motion = robo.move_to(hover, 1, arm=arm, target_yaw=yaw, target_pitch=pitch, step_clip=0.5 * u, max_steps=3)
                if motion.terminated or motion.truncated or (not motion.reached):
                    return result
                s = robo.state(arm=arm)
                donor = robo.state(arm=1 - arm)
                if not donor.holding or s.grasp_point is None:
                    return result
                target = list(s.grasp_point)
                if memory['rot_kind'] == 'pitch':
                    target[0] += 0.0008 * s.world_scale
                motion = robo.move_to(target, 1, arm=arm, target_yaw=yaw, target_pitch=pitch, step_clip=0.3 * u, max_steps=3)
                if motion.terminated or motion.truncated or (not motion.reached):
                    return result
                result = robo.set_gripper(True, arm=arm, steps=4)
    return result
import json
hs_policy = {'kind': 'probe', 'index': 7, 'version': 'window_empty_jaw_retry_s1'}
hs_version_scopes = {'window_live_alignment_s1': 'psm', 'window_empty_jaw_retry_s1': 'psm'}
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
    if selected == 'window_live_alignment_s1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'window_empty_jaw_retry_s1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'window_live_alignment_s1' and hs_guard_0_move_to_both('move_to_both', args, context['memory'], features, group):
        pass
    if selected == 'window_empty_jaw_retry_s1' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'window_live_alignment_s1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'window_empty_jaw_retry_s1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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