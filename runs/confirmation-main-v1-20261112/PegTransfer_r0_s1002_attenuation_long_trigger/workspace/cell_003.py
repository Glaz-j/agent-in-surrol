import numpy as np
import math
s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
high = min(g[2] + 3.5 * u, 0.745 * s.world_scale)
yaw = s.object_yaw
current_yaw = s.tip_euler[2]
yaw = current_yaw + ((yaw - current_yaw + math.pi / 2) % math.pi - math.pi / 2)
if not s.terminated and (not s.truncated):
    result = robo.move_to(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.4 * u, max_steps=min(6, s.steps_left))
    print('Complete descent:', result)
print('Approach state:', robo.state())