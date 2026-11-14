def hs_guard_0_move_to(method, args, memory, features, group):
    return args['gripper'] >= 0

def hs_version_0_move_to(method, args, memory, features, group, original):
    values = dict(args)
    a = args.get('arm', 0)
    s = robo.state(arm=a)
    u = 0.01 * s.world_scale
    g = s.grasp_point
    target = list(args['xyz'])
    repair = False
    receiver = False
    if not s.holding and g is not None:
        near = math.hypot(target[0] - g[0], target[1] - g[1]) <= 1.0 * u
        low = abs(target[2] - g[2]) <= 0.08 * u
        if near and low:
            repair = True
            target = list(g)
            if s.n_arms == 2:
                receiver = robo.state(arm=1 - a).holding
            if receiver and args.get('target_pitch') is not None:
                target[0] += 0.08 * u
            values['xyz'] = target
            tol = args.get('tol')
            if tol is not None:
                values['tol'] = min(tol, 0.02 * u)
    if repair and receiver and (math.hypot(s.tip_pos[0] - target[0], s.tip_pos[1] - target[1]) > 0.15 * u) and (s.steps_left >= 16):
        hover = [target[0], target[1], max(s.tip_pos[2], target[2] + 0.6 * u)]
        stage = dict(values)
        stage['xyz'] = hover
        stage['step_clip'] = 0.8 * u
        stage['max_steps'] = 3
        staged = original(stage)
        if staged.terminated or staged.truncated:
            return staged
        if not staged.reached:
            return staged
        live = robo.state(arm=a)
        if live.grasp_point is not None:
            target = list(live.grasp_point)
            if args.get('target_pitch') is not None:
                target[0] += 0.08 * u
            values['xyz'] = target
        values['step_clip'] = 0.4 * u
        values['max_steps'] = min(max(args.get('max_steps', 40), 4), max(1, live.steps_left - 6))
    result = original(values)
    return result

def hs_guard_1_set_gripper(method, args, memory, features, group):
    return args['close']

def hs_version_1_set_gripper(method, args, memory, features, group, original):
    values = dict(args)
    a = args.get('arm', 0)
    s = robo.state(arm=a)
    other_holds = False
    if s.n_arms == 2 and (not s.holding):
        other_holds = robo.state(arm=1 - a).holding
    if not s.holding and (not other_holds) and (s.steps_left >= 12):
        values['steps'] = max(args.get('steps', 4), 4)
    result = original(values)
    if not result.terminated and (not result.truncated) and (not result.grasp_constraint) and (not result.jaws_blocked) and (result.jaw_opening_final > 0.22):
        live = robo.state(arm=a)
        u = 0.01 * live.world_scale
        g = live.grasp_point
        if g is not None and live.steps_left >= 12 and (np.linalg.norm(np.array(live.tip_pos) - np.array(g)) <= 0.2 * u):
            pulse = dict(args)
            pulse['steps'] = 1
            result = original(pulse)
    return result
import json
hs_policy = {'kind': 'learned', 'models': {'local_close_completion_s1': {'scope': 'psm', 'coefficients': [0.004086189342034219, 0.0031140390164881406, -0.003206457316106333, -0.0014891978851814564, 0.0, 0.0, 0.0, -0.0067958662899987015, -0.0031180448592169822, 0.0, 4.086189348524671e-09, 0.0, 5.107736685652747e-10, 4.086189348519193e-09, 0.0, 0.0, 0.0001628215871574993], 'lower': [0.0, 0.2, 2.6376, 0.0, 0.0, 0.0, 0.0, 0.5, 0.0, 1.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.04], 'upper': [1.0, 0.82, 9.0722, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.0, 0.125, 1.0, 0.0, 0.0, 0.12], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 10, 'scene_clusters': 6}, 'local_receiver_staging_s1': {'scope': 'psm', 'coefficients': [-0.006075959852597287, 0.002171613079657351, -0.0020534027973723805, -0.0015722142799021483, 0.0016867604101758226, 0.0006193604090830186, 0.0034242749965442197, 0.0, 0.0004844539896836901, -6.0759598536149105e-09, 0.0, 0.0, -7.59494981702384e-10, 0.0, 0.0, 0.0, -6.920995169060999e-05], 'lower': [0.0, 0.34, 2.2853999999999997, 0.11805812127931516, -5.788400000000005, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.06], 'upper': [1.0, 1.0, 9.0722, 7.85915726779914, 0.5841999999999992, 1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.3], 'margins': [0.0, 0.15, 0.3, 0.3, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.125, 0.0, 0.0, 0.0, 0.15], 'samples': 14, 'scene_clusters': 8}}, 'threshold': 0.0}
hs_version_scopes = {'local_receiver_staging_s1': 'psm', 'local_close_completion_s1': 'psm'}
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
    if selected == 'local_receiver_staging_s1' and hs_guard_0_move_to('move_to', args, context['memory'], features, group):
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
    if selected == 'local_close_completion_s1' and hs_guard_1_set_gripper('set_gripper', args, context['memory'], features, group):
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