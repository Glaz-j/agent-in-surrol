import numpy as np
import math
s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
u = 0.01 * s0.world_scale
ceiling = s0.tip_pos[2]
source_grasp = np.array(s1.grasp_point)
carry_z = min(source_grasp[2] + 3.0 * u, ceiling)
print('Checkpoint', s0, s1)