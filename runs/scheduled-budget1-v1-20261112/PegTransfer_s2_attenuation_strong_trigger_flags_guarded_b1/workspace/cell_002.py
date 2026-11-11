import numpy as np
import math
s = robo.state()
print('Live state:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
high = float(g[2] + 3.5 * u)
yaw = s.object_yaw + round((s.tip_euler[2] - s.object_yaw) / math.pi) * math.pi
hover = g.copy()
hover[2] += 1.5 * u
if not s.terminated and (not s.truncated):
    print('Complete hover:', robo.move_to(hover.tolist(), gripper=1, target_yaw=yaw, step_clip=u, max_steps=7))