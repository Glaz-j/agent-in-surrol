def hs_guard_0_roll_by(method, args, memory, features, group):
    return group.get('scope', '') == 'ecm' and True

def hs_version_0_roll_by(method, args, memory, features, group, original):
    memory['calls'] = memory.get('calls', 0) + 1
    if features[1] >= 0:
        pass
    memory['other'] = memory.get('other', 0) + 1
    print('REACH_MEMORY', memory)
    return original(args)

def hs_guard_0_roll_to(method, args, memory, features, group):
    return group.get('scope', '') == 'ecm' and True

def hs_version_0_roll_to(method, args, memory, features, group, original):
    memory['calls'] = memory.get('calls', 0) + 1
    if features[1] >= 0:
        pass
    memory['other'] = memory.get('other', 0) + 1
    print('REACH_MEMORY', memory)
    return original(args)
import json
hs_policy = {'kind': 'fixed', 'version': 'ecm_reachability_identity'}
hs_version_scopes = {'ecm_reachability_identity': 'ecm'}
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
        state = robo.state()
        scale = max(1e-06, state.world_scale)
        tip = state.eef_pos
        holding = 0.0
        arms = 0.0
        observed_step = state.step
        target = args.get('xyz', args.get('xyz0'))
        target_distance = 0.0
        target_height = 0.0
        if target is not None:
            target_distance = min(10.0, float(np.linalg.norm(np.asarray(target) - np.asarray(tip))) / (0.01 * scale))
            target_height = max(-10.0, min(10.0, (target[2] - tip[2]) / (0.01 * scale)))
        goal = state.goal_dist if state.goal_dist is not None else 0.0
        features = [holding, max(0.0, min(1.0, state.steps_left / 50)), min(10.0, max(0.0, goal / (0.01 * scale))), target_distance, target_height, float(args.get('gripper', args.get('gripper0', 1)) < 0), float(bool(args.get('close', False))), arms, float(method in ('move_to', 'move_to_both', 'home')), float(method == 'set_gripper'), float(method == 'move_to_both'), min(1.0, group['action_count'] / 8.0), float(group['has_grip']), float(group['has_both']), 1.0, min(1.0, max(0.0, args.get('max_steps', args.get('steps', 0)) / 50))]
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

def hs_native_roll_by(values):
    return robo.roll_by(deg=values['deg'], tol_deg=values['tol_deg'], max_steps=values['max_steps'])

def hs_call_roll_by(context, arg0, arg1, arg2):
    args = {'deg': arg0, 'tol_deg': arg1, 'max_steps': arg2}
    selected = hs_choose(context, 'roll_by', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 'ecm_reachability_identity' and hs_guard_0_roll_by('roll_by', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'roll_by', 'applied': True}, sort_keys=True))
        result = hs_version_0_roll_by('roll_by', args, context['memory'], features, group, hs_native_roll_by)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'roll_by'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'roll_by', 'applied': False}, sort_keys=True))
    return hs_native_roll_by(args)

def hs_native_roll_to(values):
    return robo.roll_to(deg=values['deg'], tol_deg=values['tol_deg'], max_steps=values['max_steps'])

def hs_call_roll_to(context, arg0, arg1, arg2):
    args = {'deg': arg0, 'tol_deg': arg1, 'max_steps': arg2}
    selected = hs_choose(context, 'roll_to', args)
    features = list(context['features']) if context['features'] is not None else None
    group = json.loads(json.dumps(context['group']))
    if selected == 'ecm_reachability_identity' and hs_guard_0_roll_to('roll_to', args, context['memory'], features, group):
        print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'roll_to', 'applied': True}, sort_keys=True))
        result = hs_version_0_roll_to('roll_to', args, context['memory'], features, group, hs_native_roll_to)
        print('GROUP_RETURN ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'roll_to'}, sort_keys=True))
        return result
    print('GROUP_DISPATCH ' + json.dumps({'index': context['index'], 'version': selected, 'method': 'roll_to', 'applied': False}, sort_keys=True))
    return hs_native_roll_to(args)

hs_context_0 = {'group': {'scope': 'ecm', 'interface_mode': 'sequence', 'methods': ['roll_by'], 'roles': {'roll_by': ['deg', 'tol_deg', 'max_steps']}, 'action_count': 1, 'statement_count': 4, 'has_grip': False, 'has_both': False, 'key': 'aab005aa3d11b473b85452587346b1751d4b914721f761328f43ccca4700c774'}, 'memory': {}, 'version': None, 'features': None, 'index': None}
before = robo.state()
print(before)
probe = hs_call_roll_by(hs_context_0, arg0=6.0, arg2=5, arg1=None)
print(probe)