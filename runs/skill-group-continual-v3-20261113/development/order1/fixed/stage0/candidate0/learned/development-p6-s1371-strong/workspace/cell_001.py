def hs_guard_0_move_to(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    arm = args.get('arm', 0)
    if args['gripper'] > 0 and args.get('target_yaw') is not None:
        s = robo.state(arm=arm)
        u = 0.01 * s.world_scale
        if not s.holding and s.grasp_point is not None:
            g = s.grasp_point
            d = np.linalg.norm(np.array(args['xyz']) - np.array(g))
            if d <= 0.5 * u:
                yaw = s.object_yaw
                if yaw is not None:
                    error = (yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                    values['target_yaw'] = s.tip_euler[2] + error
                values['xyz'] = list(g)
                clip = args.get('step_clip')
                values['step_clip'] = min(0.3 * u, clip if clip is not None else 0.4 * u)
                tol = args.get('tol')
                values['tol'] = min(0.02 * u, tol if tol is not None else 0.02 * u)
                memory['approach_arm'] = arm
                memory['old_grasp'] = list(args['xyz'])
                memory['new_grasp'] = list(g)
                memory['unit'] = u
                memory['lift_pending'] = False
    elif args['gripper'] < 0 and memory.get('lift_pending', False) and (arm == memory.get('approach_arm')):
        old = memory['old_grasp']
        new = memory['new_grasp']
        u = memory['unit']
        xyz = args['xyz']
        if abs(xyz[0] - old[0]) <= 0.2 * u and abs(xyz[1] - old[1]) <= 0.2 * u and (xyz[2] > old[2] + 0.5 * u):
            values['xyz'] = [new[0], new[1], xyz[2]]
            clip = args.get('step_clip')
            values['step_clip'] = min(0.4 * u, clip if clip is not None else 0.4 * u)
        memory['lift_pending'] = False
    result = original(values)
    if args['gripper'] > 0 and arm == memory.get('approach_arm'):
        memory['approach_reached'] = result.reached and result.angle_reached
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return not group.get('has_grip', False) and args.get('gripper', 0) > 0

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    u = 0.01 * s.world_scale
    d = np.linalg.norm(np.array(args['xyz']) - np.array(s.tip_pos))
    if not s.holding and d > 2.0 * u:
        values['step_clip'] = u
        yaw = args.get('target_yaw')
        if yaw is not None and s.object_yaw is not None and (args.get('target_pitch') is None):
            axis_error = (yaw - s.object_yaw + math.pi / 2) % math.pi - math.pi / 2
            if abs(axis_error) < 0.05:
                error = (yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                values['target_yaw'] = s.tip_euler[2] + error
    result = original(values)
    return result

def hs_guard_0_set_gripper(method, args, memory, features, group):
    return group.get('has_grip', False) and True

def hs_version_0_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    if args.get('close', True) and args.get('arm', 0) == memory.get('approach_arm') and memory.get('approach_reached', False):
        s = robo.state(arm=args.get('arm', 0))
        if s.steps_left >= 26:
            values['steps'] = max(args.get('steps', 4), 5)
        memory['lift_pending'] = True
    elif not args.get('close', True):
        memory['lift_pending'] = False
    result = original(values)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'empty_travel_symmetric_yaw_v1': {'scope': 'psm', 'coefficients': [-0.056968397596293886, 0.01989758562397453, -0.024333790875296135, 0.10242781485178439, -0.09991616238788463, -0.044333927749833954, 0.03307888526028371, 0.0, -2.8484198675611252e-08, -5.696839735160425e-08, 0.0, 0.0, -7.1210496689232246e-09, 0.0, 0.0, 0.0, 0.0078528520184527], 'lower': [0.0, 0.28, 1.0662, 1.0966004741928563, -1.2400000000000055, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.16], 'upper': [1.0, 1.0, 8.0526, 9.773931796365266, 1.0968, 1.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 8, 'scene_clusters': 4}, 'live_aligned_acquisition_v1': {'scope': 'psm', 'coefficients': [0.023414190530921326, -0.002019605978060117, 6.864604807318754e-05, -0.005483002472742342, 3.9209424244232535e-05, -2.232166712288817e-05, 0.0, 0.0, 1.1707095268070563e-08, 8.928666849151416e-06, -8.90525265863037e-06, 0.0, 2.2350934861072965e-06, 2.3414190536132404e-08, 0.0, 0.0, 0.00028143197005742556], 'lower': [0.0, 0.2, 3.1724, 0.0, -2.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.12], 'upper': [1.0, 0.84, 7.3766, 2.5096438153650404, 0.0, 0.0, 0.0, 0.5, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.24], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 6, 'scene_clusters': 4}}, 'threshold': 0.0}
hs_version_scopes = {'live_aligned_acquisition_v1': 'psm', 'empty_travel_symmetric_yaw_v1': 'psm'}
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
    if selected == 'live_aligned_acquisition_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'empty_travel_symmetric_yaw_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'live_aligned_acquisition_v1' and hs_guard_0_set_gripper('set_gripper', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': True}, sort_keys=True))
        result = hs_version_0_set_gripper('set_gripper', args, context['memory'], features, group, hs_native_set_gripper)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'set_gripper', 'applied': False}, sort_keys=True))
    return hs_native_set_gripper(args)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
hs_context_0 = {'group': {'scope': 'psm', 'interface_mode': 'sequence', 'methods': ['move_to'], 'roles': {'move_to': ['xyz', 'gripper', 'arm', 'target_yaw', 'target_pitch', 'tol', 'step_clip', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': False, 'key': '2b375a1e5ef1c766fa6aa8f59f6ea97bc342fc360df384873dc183746051469a'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
p = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.')
print(hs_call_move_to(hs_context_0, arg0=[g[0], g[1], g[2] + 2.5 * u], arg1=1, arg3=s.object_yaw, arg6=u, arg7=15, arg2=0, arg4=None, arg5=None))