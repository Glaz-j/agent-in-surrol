"""Keep every case and physical interval; declare observation/detail omissions."""
import json
import math

STATE_COLUMNS = ['arm', 'n_arms', 'steps_left', 'holding', 'tip_minus_grasp_m',
    'place_minus_grasp_m', 'tip_euler_rad', 'object_yaw_rad', 'jaw_opening_rad',
    'goal_error_m', 'world_scale', 'terminated', 'truncated']
SIDE_COLUMNS = ['arm', 'before_state', 'after_state', 'target_minus_grasp_vector',
    'gripper', 'close', 'cap', 'step_clip_m', 'tol_m', 'target_angle_minus_object_yaw_rad',
    'reached', 'angle_reached', 'angle_error_rad', 'final_dist_m', 'grasp_constraint',
    'jaws_blocked', 'grasp_displacement_vector']
KINDS = ['move_to', 'set_gripper', 'move_to_both']


def flag(value):
    if value is None: return None
    if type(value) is not bool: raise ValueError('boolean evidence required')
    return int(value)


def key(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def project(cases):
    tables = {k: [] for k in ('vectors', 'states', 'motions', 'trajectories')}
    indices = {k: {} for k in tables}
    errors = {'metres': 0., 'radians': 0., 'unitless': 0.}
    stats = dict(cases=0, slots=0, valid_trajectories=0, unsupported=0, invalid=0,
        physical_intervals=0, physical_steps=0, paid_queries=0)

    def number(x, unit):
        if x is None: return None
        if type(x) not in (int, float) or not math.isfinite(x): raise ValueError('finite numerical feature required')
        if unit == 'unitless':
            return int(x) if x == int(x) else x
        # Store micrometres/microradians as integers rather than repeating small
        # decimal prefixes. Column units, not value magnitude, control decoding.
        y = int(round(x*1_000_000))
        errors[unit] = max(errors[unit], abs(x-y/1_000_000))
        return y

    def intern(name, row):
        token = key(row)
        if token not in indices[name]:
            indices[name][token] = len(tables[name]); tables[name].append(row)
        return indices[name][token]

    def vector(x, unit):
        if x is None: return None
        if type(x) is not list or len(x) != 3: raise ValueError('three-component vector required')
        return intern('vectors', [number(v, unit) for v in x])

    def state(x):
        goal_error = math.dist(x['desired_goal_minus_grasp_m'], x['achieved_goal_minus_grasp_m'])
        return intern('states', [x['arm'], x['n_arms'], x['steps_left'], flag(x['holding']),
            vector(x['tip_pos_minus_grasp_m'], 'metres'), vector(x['place_point_minus_grasp_m'], 'metres'),
            vector(x['tip_euler'], 'radians'), number(x['object_yaw'], 'radians'),
            number(x['jaw_opening'], 'radians'), number(goal_error, 'metres'),
            number(x['world_scale'], 'unitless'), flag(x['terminated']), flag(x['truncated'])])

    rows = []; identities = set(); controllers = None
    for case in cases:
        if case['case_index'] in identities: raise ValueError('duplicate case index')
        identities.add(case['case_index'])
        if controllers is None: controllers = list(case['controllers'])
        if set(case['controllers']) != set(controllers): raise ValueError('incomplete controller coverage')
        stats['cases'] += 1; slots = []
        for controller in controllers:
            slot = case['controllers'][controller]; stats['slots'] += 1
            if not slot['supported'] or not slot['valid']:
                if 'trajectory' in slot: raise ValueError('invalid/unsupported slot has efficacy evidence')
                disposition = slot['disposition']; stats['unsupported' if not slot['supported'] else 'invalid'] += 1
                slots.append([flag(slot['supported']), flag(slot['valid']), slot['steps'], slot['queries'], None, disposition])
                continue
            t = slot['trajectory']; stats['valid_trajectories'] += 1
            if (t['steps'] != slot['steps'] or t['queries'] != slot['queries']
                    or len(t['observations']) != t['queries']
                    or sum(m['physical_steps'] for m in t['motions']) != t['steps']):
                raise ValueError('complete physical/query accounting required')
            repairs = {i for r in slot['physical_recovery'] for i in r['physical_call_indices']}
            motion_rows = []
            for m in t['motions']:
                if m['name'] not in KINDS: raise ValueError('unreviewed physical primitive')
                stats['physical_intervals'] += 1; stats['physical_steps'] += m['physical_steps']
                sides = []
                for side in m.get('simultaneous_arms', [m]):
                    args = side.get('arguments', side); b, a, result = side['before'], side['after'], side['result']
                    if b['steps_left']-a['steps_left'] != m['physical_steps']:
                        raise ValueError('shared physical clock differs')
                    sides.append([args.get('arm', b['arm']), state(b), state(a),
                        vector(args.get('target_minus_grasp_m'), 'metres'),
                        number(args.get('gripper'), 'unitless'), flag(args.get('close')),
                        args.get('max_steps', args.get('steps')), number(args.get('step_clip_m'), 'metres'),
                        number(args.get('tol_m'), 'metres'), number(args.get('target_angle_minus_object_yaw'), 'radians'),
                        flag(result.get('reached')), flag(result.get('angle_reached')), number(result.get('angle_error'), 'radians'),
                        number(result.get('final_dist_m'), 'metres'), flag(result.get('grasp_constraint')), flag(result.get('jaws_blocked')),
                        vector(side['grasp_displacement_m'], 'metres')])
                motion_rows.append(intern('motions', [KINDS.index(m['name']), m['physical_steps'],
                    int(m['public_trace_index'] in repairs), sides]))
            stats['paid_queries'] += t['queries']
            trajectory = intern('trajectories', [flag(t['success']), t['steps'], t['queries'], motion_rows])
            slots.append([1, 1, slot['steps'], slot['queries'], trajectory, 'valid'])
        rows.append([case['case_index'], case['program'], case['condition'], slots])
    data = {'schema': 'complete-cohort-physical-projection-v1', 'controllers': controllers or [],
        'case_columns': ['case_index', 'program', 'condition', 'controller_slots'],
        'slot_columns': ['supported', 'valid', 'steps', 'queries', 'trajectory_index', 'disposition'],
        'state_columns': STATE_COLUMNS, 'state_vector_columns': [4, 5, 6], 'side_columns': SIDE_COLUMNS,
        'side_vector_columns': [3, 16], 'motion_kinds': KINDS,
        'motion_columns': ['kind', 'shared_physical_steps', 'is_repair', 'sides'],
        'trajectory_columns': ['episode_success', 'steps', 'queries', 'motion_indices'],
        **tables, 'cases': rows,
        'numeric_encoding': {'metre_columns': 'Integer micrometres: divide by 1000000 to obtain metres.',
            'radian_columns': 'Integer microradians: divide by 1000000 to obtain radians.',
            'unitless_columns': 'Unscaled, exact. Steps, counts and indices are unscaled integers.',
            'boolean_columns': '0=false, 1=true; null=not applicable. Slot supported/valid, trajectory episode_success, motion is_repair, state holding/terminated/truncated, side close/reached/angle_reached/grasp_constraint/jaws_blocked.',
            'vectors': 'Each vector component uses the units of its referring column. State tip_euler_rad is angular; other state/side vectors are lengths.'},
        'interpretation': 'All cases/controller slots and all physical primitive intervals are retained in order. Vector columns index vectors; state/trajectory/motion columns index the named tables. Column names describe decoded units; all length/angle values use the declared integer encoding. Two simultaneous arms share the outer motion step count. Full tip Euler angles, grasp-relative tip/place geometry, object yaw, jaw opening, public holding, remaining budget and geometric goal error are retained at physical boundaries. States in training traces are not free observations for deployment: new State queries must be paid. Only whole-episode success is an efficacy label; repair markers do not imply causal benefit.',
        'omissions': ['Paid-query observation snapshots and their interleaving (query counts retained).',
            'Monitor scores/features/events, raw trace indices and detailed repair witness metadata (repair membership retained).',
            'Separate object/achieved-goal/desired-goal vectors (public geometric goal error retained).',
            'Raw world translation and per-step evaluator success (already absent from normalized source feedback).'],
        'precision': 'Feedback lengths/angles quantized to integer micrometres/microradians, at most approximately 0.5 micrometre or 0.5 microradian error per scalar. Unitless values, integer steps, costs, booleans and source Python code are exact. This is a lossy declared projection, not a lossless raw-trace codec.'}
    return data, {'coverage': stats, 'max_rounding_error': errors,
                  'projected_bytes': len(key(data).encode()), 'rounding_decimals': 6}
