import numpy as np
import math
print(robo.state(0))
print(robo.state(1))
def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0