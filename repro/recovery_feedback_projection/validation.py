"""Verify every retained scalar, trajectory interval and disposition against input."""
import math


def verify_projection(source, projected):
    counts = dict(cases=0, slots=0, valid_trajectories=0, unsupported=0, invalid=0,
        physical_intervals=0, physical_steps=0, paid_queries=0)

    def same(actual, expected):
        if actual != expected:
            raise ValueError('projected evidence differs from source')

    def boolean(actual, expected):
        if expected is None:
            same(actual, None)
        elif type(actual) is not int or actual not in (0, 1) or bool(actual) != expected:
            raise ValueError('incorrect boolean encoding')

    def measured(actual, expected):
        if expected is None:
            same(actual, None)
        elif type(actual) is not int or abs(actual/1_000_000-expected) > 0.000000500001:
            raise ValueError('length/angle exceeds declared precision')

    def vector(index, expected):
        if expected is None:
            same(index, None); return
        row = projected['vectors'][index]
        same(len(row), 3)
        for a, b in zip(row, expected): measured(a, b)

    def state(index, expected):
        row = projected['states'][index]; same(len(row), 13)
        same(row[:3], [expected['arm'], expected['n_arms'], expected['steps_left']])
        boolean(row[3], expected['holding'])
        for index, name in ((4, 'tip_pos_minus_grasp_m'), (5, 'place_point_minus_grasp_m'), (6, 'tip_euler')):
            vector(row[index], expected[name])
        measured(row[7], expected['object_yaw']); measured(row[8], expected['jaw_opening'])
        measured(row[9], math.dist(expected['desired_goal_minus_grasp_m'], expected['achieved_goal_minus_grasp_m']))
        same(row[10], expected['world_scale'])
        boolean(row[11], expected['terminated']); boolean(row[12], expected['truncated'])

    same(len(source), len(projected['cases']))
    for case, row in zip(source, projected['cases']):
        counts['cases'] += 1
        same(row[:3], [case['case_index'], case['program'], case['condition']])
        same(len(row[3]), len(projected['controllers']))
        same(set(case['controllers']), set(projected['controllers']))
        for name, slot in zip(projected['controllers'], row[3]):
            counts['slots'] += 1; expected = case['controllers'][name]
            same(len(slot), 6)
            boolean(slot[0], expected['supported']); boolean(slot[1], expected['valid'])
            same(slot[2:4], [expected['steps'], expected['queries']])
            if not expected['supported'] or not expected['valid']:
                same(slot[4:], [None, expected['disposition']])
                counts['unsupported' if not expected['supported'] else 'invalid'] += 1
                continue
            counts['valid_trajectories'] += 1
            same(slot[5], 'valid'); trajectory = expected['trajectory']
            entry = projected['trajectories'][slot[4]]; same(len(entry), 4)
            boolean(entry[0], trajectory['success']); same(entry[1:3], slot[2:4])
            same(len(entry[3]), len(trajectory['motions']))
            counts['paid_queries'] += trajectory['queries']
            repairs = {i for r in expected['physical_recovery'] for i in r['physical_call_indices']}
            for index, motion in zip(entry[3], trajectory['motions']):
                m = projected['motions'][index]; same(len(m), 4)
                same(projected['motion_kinds'][m[0]], motion['name'])
                same(m[1], motion['physical_steps'])
                boolean(m[2], motion['public_trace_index'] in repairs)
                counts['physical_intervals'] += 1; counts['physical_steps'] += m[1]
                sides = motion.get('simultaneous_arms', [motion]); same(len(m[3]), len(sides))
                for s, side in zip(m[3], sides):
                    same(len(s), 17)
                    args = side.get('arguments', side); result = side['result']
                    same(s[0], args.get('arm', side['before']['arm']))
                    state(s[1], side['before']); state(s[2], side['after'])
                    vector(s[3], args.get('target_minus_grasp_m'))
                    same(s[4], args.get('gripper')); boolean(s[5], args.get('close'))
                    same(s[6], args.get('max_steps', args.get('steps')))
                    for col, key in ((7, 'step_clip_m'), (8, 'tol_m'), (9, 'target_angle_minus_object_yaw')):
                        measured(s[col], args.get(key))
                    boolean(s[10], result.get('reached')); boolean(s[11], result.get('angle_reached'))
                    measured(s[12], result.get('angle_error')); measured(s[13], result.get('final_dist_m'))
                    boolean(s[14], result.get('grasp_constraint')); boolean(s[15], result.get('jaws_blocked'))
                    vector(s[16], side['grasp_displacement_m'])
    return counts
