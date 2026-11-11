import numpy as np
import math
s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
ceiling = s0.tip_pos[2]
g = np.array(s1.grasp_point)
carry_z = min(g[2] + 3.0 * u, ceiling)
span_y = s0.grasp_point[1] - s1.grasp_point[1]
handoff_y = -0.5 * abs(span_y)
def active():
    s = robo.state()
    return not s.terminated and (not s.truncated) and (s.steps_left > 0)