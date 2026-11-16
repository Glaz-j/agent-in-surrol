"""Reconstruct native move-call boundaries from all recorded chunk evidence."""
import copy
import json


def events(directory):
    return [json.loads(line) for line in (directory/'segmentation/events.jsonl').read_text().splitlines()]


def collapse(trace, records):
    if [r['ordinal'] for r in records] != list(range(len(records))):
        raise ValueError('segmentation event coverage differs')
    output, offset, event_index = [], 0, 0
    while offset < len(trace):
        call = trace[offset]
        if call['name'] != 'move_to':
            output.append(copy.deepcopy(call)); offset += 1; continue
        if event_index >= len(records):
            raise ValueError('unrecorded move call')
        event = records[event_index]; event_index += 1
        parts = trace[offset:offset+len(event['chunks'])]
        if not parts or len(parts) != len(event['chunks']) or any(p['name'] != 'move_to' for p in parts):
            raise ValueError('chunk span is incomplete or crosses another primitive')
        args = event['arguments']; aggregate = event['returned']
        segmented = args['target_yaw'] is None and args['target_pitch'] is None and int(args['max_steps']) > 2
        if event['segmented'] != segmented:
            raise ValueError('segmentation eligibility differs')
        expected = {'arm': int(args['arm']), 'xyz': list(args['xyz']), 'gripper': float(args['gripper']),
            'target_angle': args['target_yaw'] if args['target_yaw'] is not None else args['target_pitch'],
            'tol': args['tol'], 'step_clip': args['step_clip']}
        used = 0
        for index, (part, chunk) in enumerate(zip(parts, event['chunks'])):
            allowance = min(2, int(args['max_steps'])-used) if segmented else int(args['max_steps'])
            if chunk['max_steps'] != allowance or not 0 <= chunk['steps_used'] <= max(0, allowance):
                raise ValueError('chunk allocation differs')
            if part['arguments'] != {**expected, 'max_steps': chunk['max_steps']}:
                raise ValueError('chunk command differs from the original move')
            actual = part['returned']['log']['result']
            if any(actual[k] != v for k, v in chunk.items()):
                raise ValueError('recorded public Move does not match native return')
            used += chunk['steps_used']
            stopped = chunk['reached'] or chunk['terminated'] or chunk['truncated'] or chunk['steps_used'] < allowance or used >= int(args['max_steps'])
            if segmented and stopped != (index == len(parts)-1):
                raise ValueError('chunk continuation decision differs')
        if not segmented and len(parts) != 1:
            raise ValueError('orientation/bounded call was unexpectedly split')
        calculated = {**event['chunks'][-1], 'start_xyz': event['chunks'][0]['start_xyz'],
            'steps_used': sum(p['steps_used'] for p in event['chunks']), 'max_steps': int(args['max_steps'])}
        if calculated != aggregate:
            raise ValueError('aggregate Move return differs')
        folded = copy.deepcopy(parts[-1])
        folded['arguments']['max_steps'] = int(args['max_steps'])
        folded['before'] = copy.deepcopy(parts[0]['before'])
        folded['returned']['log']['result'].update(aggregate)
        output.append(folded); offset += len(parts)
    if event_index != len(records):
        raise ValueError('extra segmentation events')
    return output


def semantic(trace):
    return [{k: v for k, v in call.items() if k != 'wall_s'} for call in trace]
