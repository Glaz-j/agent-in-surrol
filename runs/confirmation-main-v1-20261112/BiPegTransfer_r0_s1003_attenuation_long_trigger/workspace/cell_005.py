import numpy as np
import math
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
source_grasp = np.array(s1.grasp_point)
carry_z = source_grasp[2] + 3.0 * u
hover_z = s0.tip_pos[2]
span_y = s0.grasp_point[1] - s1.grasp_point[1]
handoff_y = -0.5 * span_y
def active():
    s = robo.state(0)
    return not s.terminated and (not s.truncated) and (s.steps_left > 0)