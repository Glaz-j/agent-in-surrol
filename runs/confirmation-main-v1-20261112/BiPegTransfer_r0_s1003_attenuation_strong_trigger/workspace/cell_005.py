import numpy as np
import math
left = robo.state(0)
right = robo.state(1)
print('Checkpoint', left, right)
unit = 0.01 * left.world_scale
ceiling = left.tip_pos[2]
initial_grasp = np.array(right.grasp_point)
carry_z = min(initial_grasp[2] + 3.0 * unit, ceiling)
def active():
    q = robo.state(0)
    return not q.terminated and (not q.truncated) and (q.steps_left > 0)