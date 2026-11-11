import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
ceiling = 0.745 * s0.world_scale
carry_z = min(s1.tip_pos[2] + 3.0 * u, ceiling)
okay = not (s0.terminated or s0.truncated)
def live():
    s = robo.state(0)
    return not (s.terminated or s.truncated)