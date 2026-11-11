import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
u = 0.01 * s0.world_scale
print(s0)
print(s1)
g = np.array(s1.grasp_point)
ceiling = max(s0.tip_pos[2], s1.tip_pos[2])
carry_z = min(g[2] + 3.0 * u, ceiling)
def active():
    s = robo.state(0)
    return not s.success and (not s.truncated) and (s.steps_left > 0)