"""Lossless sharing across baseline and candidate continuation records."""
import copy
import json

TRAJECTORY_KEYS = {'success', 'steps', 'queries', 'motions', 'monitor_events'}


def pack(cases):
    states, trajectories, state_lookup, trajectory_lookup = [], [], {}, {}
    columns = None
    def encode(value, where=None):
        nonlocal columns
        if isinstance(value, list): return [encode(v) for v in value]
        if not isinstance(value, dict): return value
        if '$state' in value or '$trajectory' in value: raise ValueError('reserved packing marker in input')
        if where in ('before', 'after') and 'steps_left' in value and 'holding' in value:
            keys = sorted(value)
            if columns is None: columns = keys
            if keys != columns: raise ValueError('state schema differs')
            row = [value[k] for k in columns]
            key = json.dumps(row, separators=(',', ':'), allow_nan=False)
            if key not in state_lookup: state_lookup[key] = len(states); states.append(copy.deepcopy(row))
            return {'$state': state_lookup[key]}
        encoded = {k: encode(v, k) for k, v in value.items()}
        if set(value) == TRAJECTORY_KEYS:
            key = json.dumps(encoded, sort_keys=True, separators=(',', ':'), allow_nan=False)
            if key not in trajectory_lookup:
                trajectory_lookup[key] = len(trajectories); trajectories.append(encoded)
            return {'$trajectory': trajectory_lookup[key]}
        return encoded
    records = encode(cases)
    return {'schema': 'lossless-nested-recovery-feedback-v1', 'state_columns': columns or [],
            'states': states, 'trajectories': trajectories, 'cases': records,
            'interpretation': '$state indexes states using state_columns; $trajectory indexes trajectories. Recursively resolve these references. All cases, calls, outcomes and numbers are preserved.'}


def unpack(packed):
    def decode(value):
        if isinstance(value, list): return [decode(v) for v in value]
        if not isinstance(value, dict): return value
        if set(value) == {'$state'}:
            return dict(zip(packed['state_columns'], copy.deepcopy(packed['states'][value['$state']])))
        if set(value) == {'$trajectory'}: return decode(packed['trajectories'][value['$trajectory']])
        return {k: decode(v) for k, v in value.items()}
    return decode(packed['cases'])
