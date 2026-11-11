import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print('checkpoint', s0, s1)
u = 0.01 * s0.world_scale
ceiling = s0.tip_pos[2]
carry_z = min(s1.grasp_point[2] + 3.0 * u, ceiling - 0.5 * u)
def active():
    s = robo.state(0)
    return not (s.success or s.truncated)
def budget(n):
    return min(n, robo.state(0).steps_left)
ready = False