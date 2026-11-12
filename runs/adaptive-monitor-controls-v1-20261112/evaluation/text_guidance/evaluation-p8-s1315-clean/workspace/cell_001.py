import math
s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
u = 0.01 * s0.world_scale
g0 = list(s0.grasp_point)
g1 = list(s1.grasp_point)
high = g1[2] + 3*u
safe_z = max(s0.tip_pos[2], s1.tip_pos[2], high)
center_y = 0.5 * (s0.tip_pos[1] + s1.tip_pos[1])
link_dy = g0[1] - g1[1]
handoff_y = center_y - 0.5*link_dy
hover0 = [g0[0], handoff_y + link_dy, safe_z]
hover1 = [g1[0], g1[1], g1[2] + 2*u]
budget = [s0.steps_left, not (s0.terminated or s0.truncated)]

def record(r):
    budget[0] -= r.steps_used
    budget[1] = not (r.terminated or r.truncated) and budget[0] > 0
    return r

def move(xyz, grip, arm, speed, cap, yaw=None):
    if budget[1] and cap > 0:
        r = robo.move_to(xyz, gripper=grip, arm=arm, target_yaw=yaw, step_clip=speed, max_steps=min(cap, budget[0]))
        return record(r)
    return None

def jaws(close, arm, steps):
    if budget[1]:
        return record(robo.set_gripper(close, arm=arm, steps=min(steps, budget[0])))
    return None