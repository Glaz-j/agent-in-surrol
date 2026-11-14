def hs_guard_0_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) > 0 and args.get('target_pitch') == None

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    s = robo.state(arm=args.get('arm', 0))
    split = False
    if s.n_arms == 1 and (not s.holding) and (s.grasp_point is not None):
        u = 0.01 * s.world_scale
        g = s.grasp_point
        target = np.array(args['xyz'])
        lateral = float(np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(g[:2])))
        contact_target = float(np.linalg.norm(target - np.array(g))) <= 0.1 * u
        clip = args.get('step_clip')
        if clip is None:
            clip = 0.4 * u
        budget = min(args.get('max_steps', 40), s.steps_left)
        split = contact_target and lateral <= 0.2 * u and (s.tip_pos[2] > g[2] + u) and (clip <= 0.4 * u) and (budget >= 5)
    if split:
        values['xyz'] = [g[0], g[1], g[2] + 0.5 * u]
        values['step_clip'] = 0.8 * u
        values['max_steps'] = budget - 3
        clearance = original(values)
        if clearance.terminated or clearance.truncated or (not clearance.reached):
            return clearance
        remaining = budget - clearance.steps_used
        if remaining <= 0:
            return clearance
        values = dict(args)
        values['step_clip'] = min(clip, 0.3 * u)
        values['max_steps'] = remaining
    result = original(values)
    return result

def hs_guard_1_move_to(method, args, memory, features, group):
    return args.get('gripper', -1) > 0 and args.get('target_yaw') != None and (args.get('target_pitch') == None) or (memory.get('yaw_tracking', False) and True)

def hs_version_1_move_to(method, args, memory, features, group, original):
    values = dict(args)
    tracked_move = False
    if args.get('gripper', -1) > 0 and args.get('target_pitch') is None:
        arm = args.get('arm', 0)
        s = robo.state(arm=arm)
        eligible = args.get('target_yaw') is not None or memory.get('receiver_arm', -1) == arm
        if s.n_arms == 2 and (not s.holding) and (s.grasp_point is not None) and eligible:
            donor = robo.state(arm=1 - arm)
            if donor.holding and s.object_yaw is not None:
                u = 0.01 * s.world_scale
                g = s.grasp_point
                descent = memory.get('receiver_arm', -1) == arm and args.get('target_yaw') is None
                yaw = s.object_yaw + math.pi * round((s.tip_euler[2] - s.object_yaw) / math.pi)
                budget = min(args.get('max_steps', 40), s.steps_left)
                memory['yaw_tracking'] = True
                memory['receiver_arm'] = arm
                memory['contact_ok'] = False
                memory['arrival_ok'] = False
                if not descent:
                    memory['hover_z'] = max(float(args['xyz'][2]), g[2])
                lateral = float(np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(g[:2])))
                if descent and lateral > 0.2 * u:
                    stage = dict(args)
                    stage['xyz'] = [g[0], g[1], max(memory.get('hover_z', s.tip_pos[2]), s.tip_pos[2])]
                    stage['target_yaw'] = yaw
                    stage['step_clip'] = 0.8 * u
                    stage['max_steps'] = max(1, budget - 1)
                    correction = original(stage)
                    if correction.terminated or correction.truncated or (not correction.reached):
                        return correction
                    budget = budget - correction.steps_used
                    if budget <= 0:
                        return correction
                    s = robo.state(arm=arm)
                    if s.grasp_point is None:
                        return correction
                    g = s.grasp_point
                    if s.object_yaw is not None:
                        yaw = s.object_yaw + math.pi * round((s.tip_euler[2] - s.object_yaw) / math.pi)
                z = g[2] if descent else memory['hover_z']
                values['xyz'] = [g[0], g[1], z]
                values['target_yaw'] = yaw
                values['max_steps'] = budget
                tolerance = args.get('tol')
                values['tol'] = min(tolerance, 0.02 * u) if tolerance is not None else 0.02 * u
                if descent:
                    clip = args.get('step_clip')
                    values['step_clip'] = min(clip, 0.4 * u) if clip is not None else 0.4 * u
                tracked_move = True
    result = original(values)
    if tracked_move:
        memory['arrival_ok'] = result.reached
        memory['rotation_ok'] = result.angle_reached
    return result
    if False:
        receiver = None

def hs_guard_1_move_to_both(method, args, memory, features, group):
    return memory.get('yaw_tracking', False) and False

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return memory.get('yaw_tracking', False) and True

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    tracked_move = False
    if memory.get('yaw_tracking', False):
        arm = args.get('arm', 0)
        receiver = memory.get('receiver_arm', -1)
        if args.get('close', True) and arm == receiver and (not memory.get('arrival_ok', False)):
            values['close'] = False
        if not args.get('close', True) and arm != receiver and (not memory.get('contact_ok', False)):
            values['close'] = True
    result = original(values)
    if memory.get('yaw_tracking', False):
        if args.get('close', True) and args.get('arm', 0) == memory.get('receiver_arm', -1):
            memory['contact_ok'] = bool(values.get('close', True) and result.jaws_blocked)
    return result
    if False:
        budget = None
        clip = None
        correction = None
        descent = None
        donor = None
        eligible = None
        g = None
        lateral = None
        s = None
        stage = None
        tolerance = None
        u = None
        yaw = None
        z = None
import json
hs_policy = {'kind': 'learned', 'models': {'single_clearance_descent_v1': {'scope': 'psm', 'coefficients': [0.00037856234281605553, 0.0009673186009325042, -0.001784898522411717, -0.0006008063100782547, -0.0005869991040675073, 8.475419524103673e-05, 0.0024034195065897744, 0.0, 0.001132631193385165, 3.785623387055561e-10, 0.0, 0.0, -0.0005098301901133143, -0.002039320949734428, 0.0, 0.0, -0.0003066214864569356], 'lower': [0.0, 0.34, 2.2853999999999997, 0.11805812127931516, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 7.85915726779914, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}, 'yaw_clearance_contact_chain_v1': {'scope': 'psm', 'coefficients': [-0.00012958862509670382, 0.0014281187222159937, -0.0010312923802953146, 1.6555582630668133e-06, -0.0014228542044349278, -0.0019077591803918893, 0.0019081468627077268, 0.0, 0.000568266368416736, 0.0002274019815580888, -0.0002274021111467086, 0.0, -5.690399042746824e-05, -0.00045501800806226886, 0.0, 0.0, -0.00012762742463117674], 'lower': [0.0, 0.2, 2.2853999999999997, 0.0, -5.788400000000005, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 7.85915726779914, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.375, 1.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'single_clearance_descent_v1': 'psm', 'yaw_clearance_contact_chain_v1': 'psm'}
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
    if selected == 'single_clearance_descent_v1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_move_to('move_to', args, context['memory'], features, group, hs_native_move_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'move_to'}, sort_keys=True))
        return result
    if selected == 'yaw_clearance_contact_chain_v1' and hs_guard_1_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'yaw_clearance_contact_chain_v1' and hs_guard_1_move_to_both('move_to_both', args, context['memory'], features, group):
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
    if selected == 'yaw_clearance_contact_chain_v1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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