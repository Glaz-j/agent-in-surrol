"""Replay with the actual ablated rule; reject any suppressed repeat."""
from unittest.mock import patch
from repro.recovery_motion_progress import analysis as full
from .control import YieldOnlyMotion

load_events = full.load_events


def replay(trace, recorded):
    with patch.object(full, 'ProgressMotion', YieldOnlyMotion):
        result = full.replay(trace, recorded)
    if result['zero_step_repeated_target_returns']:
        raise ValueError('ablation must execute repeated-target native moves')
    return result
