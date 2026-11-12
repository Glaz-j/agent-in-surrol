"""Extend reviewed attenuation to PSM transfer; ECM receives clean execution only."""
from repro.counterexample_search.domain import specification as reviewed_specification, TASKS

PSM = ('NeedlePick', 'PegTransfer', 'BiPegTransfer', 'NeedleReach', 'GauzeRetrieve', 'NeedleRegrasp')
ECM = ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack')
CLEAN = {'dx': 0., 'dy': 0., 'start': 6, 'duration': 6, 'gain': 1.}
STRONG = {**CLEAN, 'gain': .25}
NOVEL = {'dx': 0., 'dy': 0., 'start': 10, 'duration': 10, 'gain': .35}
MIXED = {'dx': .006, 'dy': .003, 'start': 6, 'duration': 12, 'gain': .25}


def specification(parameters, task, horizon):
    if task not in PSM + ECM: raise ValueError('unsupported robot task')
    if task not in TASKS and (parameters.get('dx') != 0 or parameters.get('dy') != 0):
        raise ValueError('fixture translation not reviewed for this task')
    if task in ECM and parameters != CLEAN: raise ValueError('ECM clean execution only')
    # The unchanged reviewed validator constrains numeric parameters. For other
    # PSM tasks only its common attenuation path is enabled, never its geometry.
    return reviewed_specification(parameters, task if task in TASKS else TASKS[0], horizon)
