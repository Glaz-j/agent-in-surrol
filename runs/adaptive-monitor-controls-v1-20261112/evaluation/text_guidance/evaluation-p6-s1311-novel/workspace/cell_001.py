import math
s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
p = list(s.place_point)
high = g[2] + 3.5 * u
budget = [s.steps_left, not (s.terminated or s.truncated)]

def record(r):
    budget[0] -= r.steps_used
    budget[1] = not (r.terminated or r.truncated) and budget[0] > 0
    return r

def move(xyz, grip, speed, cap, yaw=None):
    if budget[1] and cap > 0:
        r = robo.move_to(xyz, gripper=grip, target_yaw=yaw, step_clip=speed, max_steps=min(cap, budget[0]))
        return record(r)
    return None

def jaws(close, steps):
    if budget[1]:
        return record(robo.set_gripper(close, steps=min(steps, budget[0])))
    return None