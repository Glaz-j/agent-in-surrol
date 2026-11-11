import numpy as np
import math
a = robo.state(0)
b = robo.state(1)
print('Live checkpoint', a, b)
u = 0.01 * a.world_scale
ceiling = max(a.tip_pos[2], b.tip_pos[2])
carry_z = min(b.tip_pos[2] + 3.0 * u, ceiling)
handoff_ready = False
def active():
    s = robo.state(0)
    return not s.success and (not s.truncated) and (s.steps_left > 0)