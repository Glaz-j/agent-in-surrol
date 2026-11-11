import numpy as np
import math
a = robo.state(0)
b = robo.state(1)
print('Recovery checkpoint', a, b)
u = 0.01 * a.world_scale
ceiling = max(a.tip_pos[2], b.tip_pos[2])
def running():
    s = robo.state(0)
    return not s.terminated and (not s.truncated) and (s.steps_left > 0)
def yaw_for(s):
    return s.tip_euler[2] + (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2