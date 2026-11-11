import numpy as np
import math
left = robo.state(0)
right = robo.state(1)
print('checkpoint', left, right)
u = 0.01 * right.world_scale
source = np.array(right.grasp_point, dtype=float)
carry_z = min(source[2] + 3 * u, 0.745 * right.world_scale)
active = not (right.terminated or right.truncated)