import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
source = np.array(s1.grasp_point, dtype=float)
carry_z = min(source[2] + 3.0 * u, 0.745 * s0.world_scale)
okay = not (s0.terminated or s0.truncated)
def live():
    s = robo.state(0)
    return not (s.terminated or s.truncated)