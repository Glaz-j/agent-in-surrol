"""Replay every progress decision using only the actual paid native trace."""
from dataclasses import fields
import json
from pathlib import Path
import tempfile

from repro.code_as_action.surrol_adapter import State, Move, MovePair, Gripper
from .control import ProgressMotion


def load_events(directory):
    return [json.loads(line) for line in (directory/'segmentation/events.jsonl').read_text().splitlines()]


def value(cls, data):
    return cls(**{f.name: data[f.name] for f in fields(cls) if f.name in data})


class TraceRobot:
    """No simulator access: unexpected reads/actions fail the decision audit."""
    def __init__(self, trace):
        self.trace = trace; self.cursor = 0
        self.world_scale = trace[0]['before'][0]['world_scale']

    def take(self, name, args):
        if self.cursor >= len(self.trace):
            raise ValueError('controller requests an unobserved native call')
        row = self.trace[self.cursor]
        if row['name'] != name or row['arguments'] != args:
            raise ValueError('controller native command/query differs from evidence')
        self.cursor += 1
        return row['returned']['state'] if name == 'view_env_state' else row['returned']['log']['result']

    def state(self, arm=0, step=-1):
        return value(State, self.take('view_env_state', {'arm': int(arm), 'step': int(step)}))

    def move_to(self, xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None,
                tol=None, step_clip=None, max_steps=40):
        args = dict(xyz=list(xyz), gripper=float(gripper), arm=int(arm),
            target_angle=target_yaw if target_yaw is not None else target_pitch,
            tol=tol, step_clip=step_clip, max_steps=int(max_steps))
        return value(Move, self.take('move_to', args))

    def set_gripper(self, close=True, *, arm=0, steps=4):
        return value(Gripper, self.take('set_gripper', dict(close=bool(close), arm=int(arm), steps=int(steps))))

    def move_to_both(self, xyz0, gripper0, xyz1, gripper1, *, target_angle0=None,
                     target_angle1=None, tol=None, step_clip=None, max_steps=40):
        args = dict(xyz0=list(xyz0), gripper0=float(gripper0), xyz1=list(xyz1), gripper1=float(gripper1),
            target_angle0=target_angle0, target_angle1=target_angle1, tol=tol, step_clip=step_clip, max_steps=int(max_steps))
        data = self.take('move_to_both', args)
        return MovePair(first=value(Move, data['first']), second=value(Move, data['second']))


def replay(trace, recorded):
    if not trace:
        raise ValueError('complete native trace required')
    native = [e for e in recorded if e['kind'] == 'native']
    groups = [e for e in recorded if e['kind'] == 'move']
    if (len(native) != len(trace) or [e['index'] for e in native] != list(range(len(trace)))
            or [e['index'] for e in groups] != list(range(len(groups)))):
        raise ValueError('complete ordered native and source-move coverage required')
    robot = TraceRobot(trace); group = 0
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)/'journal'; ProgressMotion(robot, dest)
        while group < len(groups) or robot.cursor < len(trace):
            if group < len(groups) and groups[group]['native_start'] == robot.cursor:
                robot.move_to(**groups[group]['arguments']); group += 1
            else:
                if group < len(groups) and groups[group]['native_start'] < robot.cursor:
                    raise ValueError('overlapping top-level move spans')
                if robot.cursor >= len(trace):
                    raise ValueError('missing native prefix for move')
                row = trace[robot.cursor]
                method = {'view_env_state': robot.state, 'set_gripper': robot.set_gripper,
                          'move_to_both': robot.move_to_both}.get(row['name'])
                if method is None:
                    raise ValueError('native motion without a complete source-move record')
                method(**row['arguments'])
        actual = [json.loads(line) for line in (dest/'events.jsonl').read_text().splitlines()]
        if actual != recorded:
            raise ValueError('progress decisions or public return values do not replay')
    stops = [g for g in groups if g['reason'] == 'holding_stagnation']
    first_stop_step = trace[stops[0]['native_stop']-1]['after'][0]['step'] if stops else None
    return {'all_decisions_replayed': True, 'native_calls': len(native), 'source_move_calls': len(groups),
        'paid_probes': sum(len(g['probes']) for g in groups),
        'holding_stagnation_stops': len(stops),
        'zero_step_repeated_target_returns': sum(g['reason'] == 'repeat_stagnation' for g in groups),
        'first_stop_step': first_stop_step,
        'scope': 'Decisions reconstructed from complete paid public evidence; no recovery-effect claim from a stop or zero-step return.'}
