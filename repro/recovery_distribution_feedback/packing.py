"""Share exact repeated states and trajectories without selecting cases."""
import copy
import json


def key(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def state_sites(trajectory):
    for motion in trajectory['motions']:
        for side in motion.get('simultaneous_arms', [motion]):
            yield side, 'before'
            yield side, 'after'
    for query in trajectory['observations']:
        yield query, 'state'


def pack(cases):
    states, columns, state_lookup = [], None, {}
    trajectories, trajectory_lookup = [], {}
    records = copy.deepcopy(cases)
    for case in records:
        for slot in case['controllers'].values():
            if 'trajectory' not in slot: continue
            trajectory = copy.deepcopy(slot['trajectory'])
            for owner, name in state_sites(trajectory):
                state = owner[name]
                if columns is None: columns = sorted(state)
                if sorted(state) != columns: raise ValueError('normalized state schema differs')
                values = [state[c] for c in columns]; token = key(values)
                if token not in state_lookup:
                    state_lookup[token] = len(states); states.append(values)
                owner[name] = {'state_index': state_lookup[token]}
            token = key(trajectory)
            if token not in trajectory_lookup:
                trajectory_lookup[token] = len(trajectories); trajectories.append(trajectory)
            slot['trajectory'] = {'trajectory_index': trajectory_lookup[token]}
    return {'schema': 'complete-distribution-shared-feedback-v1', 'state_columns': columns or [],
            'states': states, 'trajectories': trajectories, 'cases': records}


def unpack(packed):
    if packed['schema'] != 'complete-distribution-shared-feedback-v1': raise ValueError('unknown packing schema')
    records = copy.deepcopy(packed['cases']); columns = packed['state_columns']
    for case in records:
        for slot in case['controllers'].values():
            if 'trajectory' not in slot: continue
            trajectory = copy.deepcopy(packed['trajectories'][slot['trajectory']['trajectory_index']])
            for owner, name in state_sites(trajectory):
                values = copy.deepcopy(packed['states'][owner[name]['state_index']])
                if len(values) != len(columns): raise ValueError('state row width differs')
                owner[name] = dict(zip(columns, values))
            slot['trajectory'] = trajectory
    return records
