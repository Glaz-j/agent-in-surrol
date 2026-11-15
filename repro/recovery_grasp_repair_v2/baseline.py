"""Correct only the per-step motion cap to the documented native 10 mm limit."""
from repro.recovery_grasp_repair.baseline import BODY as V1_BODY, MONITOR

OLD = 'repair_speed = max(float(speed) if speed is not None else 0.0, 0.012*state.world_scale)'
NEW = 'repair_speed = min(0.01*state.world_scale, max(float(speed) if speed is not None else 0.0, 0.01*state.world_scale))'
if V1_BODY.count(OLD) != 1: raise ValueError('expected exact v1 speed expression')
BODY = V1_BODY.replace(OLD, NEW)
