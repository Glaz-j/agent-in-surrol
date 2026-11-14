def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('target_yaw') != None and args.get('gripper', -1) > 0 or False

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    memory['receiver'] = args.get('arm', 0)
    result = original(values)
    return result
    if False:
        arm = None
        donor = None
        receiver = None
        receiving = None
        settle = None

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) > 0 and (args.get('target_yaw') != None or memory.get('receiver', -1) == args.get('arm', 0)) or False

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args.get('target_yaw') is not None:
        memory['receiver'] = arm
    s = robo.state(arm=arm)
    u = 0.01 * s.world_scale
    fine = False
    if not s.holding and s.n_arms == 2 and (s.grasp_point is not None) and (s.object_yaw is not None):
        donor = robo.state(arm=1 - arm)
        g = s.grasp_point
        target = list(args['xyz'])
        horizontal = math.sqrt((target[0] - g[0]) ** 2 + (target[1] - g[1]) ** 2)
        if donor.holding and horizontal <= u:
            target[0] = g[0]
            target[1] = g[1]
            delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
            values['target_yaw'] = s.tip_euler[2] + delta
            if abs(target[2] - g[2]) <= 0.5 * u:
                target[2] = g[2]
                values['tol'] = 0.02 * u
                values['step_clip'] = min(args.get('step_clip') or 0.4 * u, 0.4 * u)
                fine = True
            values['xyz'] = target
    result = original(values)
    if fine and (not result.reached) and (not result.terminated) and (not result.truncated) and (result.final_dist <= 0.4 * u) and (not memory.get('refined', False)):
        after = robo.state(arm=arm)
        if after.steps_left >= 14:
            memory['refined'] = True
            values['target_yaw'] = None
            values['max_steps'] = 2
            result = original(values)
    memory['fine_reached'] = fine and result.reached
    return result
    if False:
        receiver = None
        receiving = None
        settle = None

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return memory.get('receiver', -1) >= 0

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    receiver = memory['receiver']
    arm = args.get('arm', 0)
    if not args.get('close', True) and arm != receiver and memory.get('closed', False) and memory.get('blocked', False) and (0.05 < memory.get('jaw', 0.0) < 0.35) and (not memory.get('settled', False)):
        donor = robo.state(arm=arm)
        receiving = robo.state(arm=receiver)
        if donor.n_arms == 2 and donor.holding and (not receiving.holding) and (donor.steps_left >= 12):
            memory['settled'] = True
            settle = robo.set_gripper(True, arm=receiver, steps=2)
            if settle.terminated or settle.truncated:
                return settle
    result = original(values)
    if args.get('close', True) and arm == receiver:
        memory['closed'] = True
        memory['blocked'] = result.jaws_blocked
        memory['jaw'] = result.jaw_opening_final
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return memory.get('receiver', -1) >= 0

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    receiver = memory['receiver']
    if args.get('close', True) and arm == receiver and memory.get('fine_reached', False):
        s = robo.state(arm=arm)
        if s.steps_left >= 10:
            values['steps'] = max(args.get('steps', 4), 4)
    if not args.get('close', True) and arm != receiver and memory.get('closed', False) and memory.get('blocked', False) and (0.05 < memory.get('jaw', 0.0) < 0.35) and (not memory.get('settled', False)):
        donor = robo.state(arm=arm)
        receiving = robo.state(arm=receiver)
        if donor.n_arms == 2 and donor.holding and (not receiving.holding) and (donor.steps_left >= 12):
            memory['settled'] = True
            settle = robo.set_gripper(True, arm=receiver, steps=2)
            if settle.terminated or settle.truncated:
                return settle
    result = original(values)
    if args.get('close', True) and arm == receiver:
        memory['closed'] = True
        memory['blocked'] = result.jaws_blocked
        memory['jaw'] = result.jaw_opening_final
    return result
    if False:
        after = None
        delta = None
        fine = None
        g = None
        horizontal = None
        target = None
        u = None
import json
hs_policy = {'kind': 'probe', 'index': 1, 'version': 'contact_dwell_before_release'}
hs_version_scopes = {'contact_dwell_before_release': 'psm', 'tracked_contact_handoff': 'psm'}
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
    if selected == 'contact_dwell_before_release' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'tracked_contact_handoff' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to_both', 'applied': False}, sort_keys=True))
    return hs_native_move_to_both(args)

def hs_native_set_gripper(values):
    return robo.set_gripper(close=values['close'], arm=values['arm'], steps=values['steps'])

def hs_call_set_gripper(context, arg0, arg1, arg2):
    args = {'close': arg0, 'arm': arg1, 'steps': arg2}
    selected = hs_choose(context, 'set_gripper', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 'contact_dwell_before_release' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    if selected == 'tracked_contact_handoff' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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