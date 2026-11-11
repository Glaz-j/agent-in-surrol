import numpy as np
import math
def active_transfer():
    s = robo.state(0)
    return not s.terminated and (not s.truncated) and (s.steps_left > 0)
def aligned_angle(s):
    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    return s.tip_euler[2] + delta