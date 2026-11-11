import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
source_grasp = np.array(s1.grasp_point)
transport_z = source_grasp[2] + 3.0 * u
hover_z = s0.tip_pos[2]
active = not (s0.terminated or s0.truncated)