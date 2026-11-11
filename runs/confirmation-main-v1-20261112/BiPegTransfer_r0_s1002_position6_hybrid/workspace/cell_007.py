import numpy as np
import math
s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
u = 0.01 * s0.world_scale
g_source = np.array(s1.grasp_point)
transport_z = g_source[2] + 3.0 * u
hover_z = s0.tip_pos[2]
print('Live checkpoint', s0, s1)
def active():
    s = robo.state()
    return not (s.success or s.truncated) and s.steps_left > 0