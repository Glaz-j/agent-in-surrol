import numpy as np
import math
s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
high = float(g[2] + 3.5 * u)
yaw = s.tip_euler[2] + ((s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
approach_ok = False
if not s.terminated and (not s.truncated):
    approach = robo.move_to(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.39 * u, max_steps=min(10, s.steps_left))
    print('Approach:', approach)
    approach_ok = approach.reached