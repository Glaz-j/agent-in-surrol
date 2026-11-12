import math
s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
u = 0.01 * s0.world_scale
budget = [s0.steps_left, not (s0.terminated or s0.truncated)]

def record(r):
    budget[0] -= r.steps_used
    budget[1] = not (r.terminated or r.truncated) and budget[0] > 0
    return r

def move(xyz, grip, arm, cap, pitch=None):
    if budget[1] and cap > 0:
        r = robo.move_to(xyz, gripper=grip, arm=arm, target_pitch=pitch, step_clip=0.5*u, max_steps=min(cap, budget[0]))
        return record(r)
    return None

def jaws(close, arm, steps):
    if budget[1]:
        return record(robo.set_gripper(close, arm=arm, steps=min(steps, budget[0])))
    return None