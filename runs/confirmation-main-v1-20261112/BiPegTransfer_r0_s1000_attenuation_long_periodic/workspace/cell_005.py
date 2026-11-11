import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
g = np.array(s1.grasp_point)
ceiling = s0.tip_pos[2]
carry_z = min(g[2] + 3.0 * u, ceiling)
span_y = s0.grasp_point[1] - s1.grasp_point[1]
handoff_y = 0.32 * u - span_y