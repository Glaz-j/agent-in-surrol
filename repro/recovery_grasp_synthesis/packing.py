"""Lossless state/trajectory sharing for the bounded model context."""
import copy
import json


def pack(cases):
    states, columns, lookup, trajectories, trajectories_lookup = [], None, {}, [], {}
    def state_ref(value):
        nonlocal columns
        keys = sorted(value)
        if columns is None: columns = keys
        if keys != columns: raise ValueError('normalized state schemas differ')
        values = [value[k] for k in columns]; key = json.dumps(values, separators=(',', ':'), allow_nan=False)
        if key not in lookup: lookup[key] = len(states); states.append(values)
        return {'state_index': lookup[key]}
    records = []
    for case in cases:
        row = {k: case[k] for k in ('program', 'condition')}
        for name in ('xy_endpoint_control', 'regrasp_no_binding_update', 'regrasp_with_xy'):
            trajectory = copy.deepcopy(case[name])
            for motion in trajectory['motions']:
                for arm in motion.get('simultaneous_arms', [motion]):
                    arm['before'] = state_ref(arm['before']); arm['after'] = state_ref(arm['after'])
            key = json.dumps(trajectory, sort_keys=True, separators=(',', ':'), allow_nan=False)
            if key not in trajectories_lookup:
                trajectories_lookup[key] = len(trajectories); trajectories.append(trajectory)
            row[name] = {'trajectory_index': trajectories_lookup[key]}
        records.append(row)
    return {'schema': 'lossless-shared-states-and-trajectories-v1', 'state_columns': columns or [],
            'states': states, 'trajectories': trajectories, 'cases': records,
            'interpretation': 'Each state_index selects a row of states aligned with state_columns. Each trajectory_index selects a complete trajectory. Equal states/trajectories are stored once; no case, outcome, motion, number or failure is removed.'}


def unpack(value):
    result = []
    for row in value['cases']:
        case = {k: row[k] for k in ('program', 'condition')}
        for name in ('xy_endpoint_control', 'regrasp_no_binding_update', 'regrasp_with_xy'):
            trajectory = copy.deepcopy(value['trajectories'][row[name]['trajectory_index']])
            for motion in trajectory['motions']:
                for arm in motion.get('simultaneous_arms', [motion]):
                    for when in ('before', 'after'):
                        values = value['states'][arm[when]['state_index']]
                        arm[when] = dict(zip(value['state_columns'], values))
            case[name] = trajectory
        result.append(case)
    return result
