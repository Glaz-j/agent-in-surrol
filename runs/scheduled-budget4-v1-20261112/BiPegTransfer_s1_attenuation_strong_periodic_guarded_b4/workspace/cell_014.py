import numpy as np
s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)
u = 0.01 * s0.world_scale
ceiling = 0.745 * s0.world_scale
def active():
    s = robo.state(0)
    return not (s.terminated or s.truncated)