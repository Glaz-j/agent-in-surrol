import numpy as np
import math
def running():
    q = robo.state(0)
    return not q.success and (not q.truncated) and (q.steps_left > 0)
left = robo.state(0)
right = robo.state(1)
print(left)
print(right)
unit = 0.01 * left.world_scale
ceiling_z = max(left.tip_pos[2], right.tip_pos[2])
handoff_closed = False