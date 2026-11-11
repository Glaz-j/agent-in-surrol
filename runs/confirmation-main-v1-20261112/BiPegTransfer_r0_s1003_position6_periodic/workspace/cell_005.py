import numpy as np
import math
left = robo.state(0)
right = robo.state(1)
u = 0.01 * right.world_scale
ceiling = left.tip_pos[2]
original_grasp = np.array(right.grasp_point)
carry_height = min(original_grasp[2] + 3.0 * u, ceiling)
def active():
    s = robo.state(0)
    return not s.terminated and (not s.truncated) and (s.steps_left > 0)