"""Pure clean-trace planning; no outcome-based checkpoint selection."""

PHYSICAL = frozenset(('move_to', 'move_to_both', 'set_gripper'))


def checkpoints(events, actions, trace, sites, *, horizon=50, duration=3):
    if (type(horizon) is not int or type(duration) is not int or not 1 <= duration <= 6
            or [a['step'] for a in actions] != list(range(len(actions)))
            or len(actions) > horizon or len(events) > len(sites)
            or [e['index'] for e in events] != list(range(len(events)))):
        raise ValueError('complete ordered clean source/action evidence required')
    cursor = 0
    for call in trace:
        if call['name'] not in PHYSICAL: continue
        before, after = call['before'], call['after']
        start, stop = before[0]['step'], after[0]['step']
        if (start != cursor or stop < start or len(before) != len(after)
                or any(s['step'] != start for s in before) or any(s['step'] != stop for s in after)):
            raise ValueError('physical trace clock/coverage differs')
        cursor = stop
    if cursor != len(actions): raise ValueError('trace does not cover all physical actions')
    last = -1
    for event in events:
        if (type(event['step']) is not int or not last <= event['step'] <= cursor
                or type(event['repair_steps']) is not int or event['repair_steps'] < 0
                or event['step'] + event['repair_steps'] > cursor
                or type(event['allowed']) is not bool):
            raise ValueError('source checkpoint clock/decision invalid')
        last = event['step']
    rows = []
    for index, site in enumerate(sites):
        row = {'checkpoint':index, 'source_statement':site['statement'], 'supported':False}
        if index >= len(events):
            row['reason'] = 'source_checkpoint_not_visited'; rows.append(row); continue
        event = events[index]; start = event['step']
        row.update(clean_step=start, clean_monitor_allowed=event['allowed'],
                   clean_repair_steps=event['repair_steps'])
        if not event['allowed']:
            row['reason'] = 'source_checkpoint_not_live'
        elif not 1 <= start or start + duration > horizon:
            row['reason'] = 'full_declared_window_outside_native_horizon'
        elif start >= len(actions):
            row['reason'] = 'no_subsequent_clean_physical_action'
        else:
            following = [(i, c) for i, c in enumerate(trace) if c['name'] in PHYSICAL
                and c['before'][0]['step'] == start < c['after'][0]['step']]
            if len(following) != 1:
                raise ValueError('checkpoint must precede exactly one positive-duration native call')
            trace_index, call = following[0]
            row.update(supported=True, reason=None, start_step=start,
                stop_step_exclusive=start+duration, first_action=actions[start]['requested'],
                first_primitive=call['name'], first_trace_index=trace_index,
                state_before_first_action=call['before'])
        rows.append(row)
    return rows


def unique_schedules(rows):
    """Coincident zero-step checkpoints share a schedule, not extra repetitions."""
    first, output = {}, []
    for row in rows:
        copy = dict(row)
        if row['supported']:
            key = (row['controller'], row['program'], row['seed'], row['fault_arm'],
                   row['start_step'], row['stop_step_exclusive'])
            copy['schedule_representative'] = first.setdefault(key, row['id'])
            copy['schedule_alias'] = copy['schedule_representative'] != row['id']
        output.append(copy)
    return output
