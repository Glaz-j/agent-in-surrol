import numpy as np
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
g1 = np.array(s1.grasp_point)
ceiling = s0.tip_pos[2]
high = min(g1[2] + 3.0 * u, ceiling)
span_y = abs(s0.grasp_point[1] - s1.grasp_point[1])
handoff_y = -0.5 * span_y