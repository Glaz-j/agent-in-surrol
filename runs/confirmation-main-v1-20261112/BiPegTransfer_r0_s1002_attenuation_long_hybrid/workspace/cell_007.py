import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print('Checkpoint', s0, s1)
u = 0.01 * s0.world_scale
ceiling = s0.tip_pos[2]
g = np.array(s1.grasp_point)
carry_z = min(g[2] + 3.0 * u, ceiling)
def active():
    s = robo.state(0)
    return not s.terminated and (not s.truncated) and (s.steps_left > 0)