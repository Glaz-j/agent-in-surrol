import numpy as np
import math
s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
high = float(g[2] + 3.5 * u)
yaw = s.object_yaw
if yaw is not None:
    yaw = s.tip_euler[2] + ((yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
if not s.terminated and (not s.truncated):
    approach = robo.move_to(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.3 * u, max_steps=min(4, s.steps_left))
    print('Finish descent:', approach)