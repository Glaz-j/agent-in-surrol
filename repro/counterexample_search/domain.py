"""Finite development domain; these parameters are never runtime policy inputs."""
import math

from repro.program_learning.artifacts import digest

TASKS = ('NeedlePick', 'PegTransfer', 'BiPegTransfer')
VERSION = 'adaptive-physical-scenarios-v1'


def specification(parameters, task, horizon):
    if task not in TASKS or type(horizon) is not int or horizon < 1:
        raise ValueError('unreviewed physical domain')
    if type(parameters) is not dict or set(parameters) != {'dx', 'dy', 'start', 'duration', 'gain'}:
        raise ValueError('scenario parameter fields')
    p = parameters
    if any(type(p[k]) not in (int, float) or not math.isfinite(p[k]) for k in ('dx', 'dy', 'gain')):
        raise ValueError('finite scenario coordinates/gain required')
    if abs(p['dx']) > .006 or abs(p['dy']) > .003 or not .1 <= p['gain'] <= 1:
        raise ValueError('scenario outside reviewed physical bounds')
    if (type(p['start']) is not int or type(p['duration']) is not int
            or not 0 <= p['start'] < horizon or not 1 <= p['duration'] <= 20
            or p['start'] + p['duration'] > horizon):
        raise ValueError('attenuation interval outside native horizon')
    physical = {'translation_m': [float(p['dx']), float(p['dy']), 0.0],
                'attenuation': {'start_step': p['start'], 'stop_step_exclusive': p['start'] + p['duration'],
                                'gain': float(p['gain'])} if p['gain'] < 1 else None}
    return {'version': VERSION, 'condition': 'adaptive-' + digest(physical)[:16], **physical}


def features(parameters):
    # Distances concern physical parameters only; no labels, outcomes or seeds.
    p = parameters
    return [p['dx'] / .006, p['dy'] / .003, p['start'] / 50,
            p['duration'] / 20 if p['gain'] < 1 else 0., 1. - p['gain']]


def pool(task, horizon):
    values = [{'dx': 0., 'dy': 0., 'start': 6, 'duration': 6, 'gain': 1.},
              {'dx': 0., 'dy': 0., 'start': 6, 'duration': 6, 'gain': .25}]
    for start in (2, 6, 12, 24):
        for duration in (6, 12, 20):
            for gain in (.1, .25, .5):
                if start + duration <= horizon:
                    values.append({'dx': 0., 'dy': 0., 'start': start, 'duration': duration, 'gain': gain})
    for dx, dy in ((-.006, 0.), (.006, 0.), (0., -.003), (0., .003),
                   (-.006, -.003), (-.006, .003), (.006, -.003), (.006, .003)):
        for gain in (1., .25):
            values.append({'dx': dx, 'dy': dy, 'start': 6, 'duration': 12, 'gain': gain})
    unique = {}
    for p in values:
        spec = specification(p, task, horizon)
        unique.setdefault(spec['condition'], {'id': spec['condition'], 'parameters': p,
                                             'specification': spec, 'features': features(p)})
    return list(unique.values())
