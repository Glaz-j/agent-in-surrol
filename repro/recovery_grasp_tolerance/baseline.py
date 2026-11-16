"""Change only the contact-descent tolerance to half a millimetre."""
from repro.recovery_grasp_repair_v2.baseline import BODY as ORIGINAL_BODY, MONITOR

OLD = 'result = robo.move_to(grasp, gripper=1, arm=arm, target_yaw=current.object_yaw, target_pitch=pitch, tol=tol, step_clip=repair_speed, max_steps=min(3, stop-current.step-3))'
NEW = OLD.replace('tol=tol,', 'tol=0.0005*state.world_scale,')
if ORIGINAL_BODY.count(OLD) != 1: raise ValueError('unique contact descent required')
BODY = ORIGINAL_BODY.replace(OLD, NEW)
