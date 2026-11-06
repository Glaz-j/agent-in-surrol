import math

def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def remaining(cap):
    return min(cap, robo.state(0).steps_left)

def near(a, b, tolerance):
    return sum([(a[i] - b[i]) ** 2 for i in range(3)]) <= tolerance ** 2
