import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
ceiling = max(s0.tip_pos[2], s1.tip_pos[2])
g = np.array(s1.grasp_point)
carry_z = min(g[2] + 3.0 * u, ceiling)
def active():
    s = robo.state(0)
    return not s.terminated and (not s.truncated)
if active():
    print(robo.move_to(g.tolist(), 1, arm=1, step_clip=0.3 * u, max_steps=2))