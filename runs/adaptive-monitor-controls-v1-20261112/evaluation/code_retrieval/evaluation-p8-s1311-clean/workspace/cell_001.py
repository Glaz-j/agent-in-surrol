import math

def run():
    s0 = robo.state(arm=0)
    if s0.terminated or s0.truncated:
        return
    s1 = robo.state(arm=1)
    u = 0.01*s0.world_scale
    g0 = list(s0.grasp_point)
    g1 = list(s1.grasp_point)
    high = g1[2]+3*u
    safe0 = s0.tip_pos[2]
    safe1 = s1.tip_pos[2]
    mid_y = 0.5*(s0.tip_pos[1]+s1.tip_pos[1])
    link_dy = g0[1]-g1[1]
    donor_y = mid_y-0.5*link_dy
    receiver_y = mid_y+0.5*link_dy
    hover0 = [g0[0], receiver_y, safe0]
    hover1 = [g1[0], g1[1], g1[2]+2*u]
    r = robo.move_to_both(hover0, 1, hover1, 1, target_angle0=s0.object_yaw+math.pi, target_angle1=s1.object_yaw, step_clip=u, max_steps=8)
    if r.first.terminated or r.first.truncated:
        return
    r = robo.move_to(g1, gripper=1, arm=1, step_clip=0.5*u, max_steps=6)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, arm=1, steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.move_to([g1[0], g1[1], high], gripper=-1, arm=1, step_clip=0.7*u, max_steps=6)
    if r.terminated or r.truncated:
        return
    r = robo.move_to([g1[0], donor_y, high], gripper=-1, arm=1, step_clip=0.7*u, max_steps=8)
    if r.terminated or r.truncated:
        return
    q0 = robo.state(arm=0)
    handoff = list(q0.grasp_point)
    r = robo.move_to([handoff[0], handoff[1], safe0], gripper=1, arm=0, target_yaw=q0.object_yaw+math.pi, step_clip=u, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(handoff, gripper=1, arm=0, step_clip=0.4*u, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, arm=0, steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(False, arm=1, steps=2)
    if r.terminated or r.truncated:
        return
    q1 = robo.state(arm=1)
    r = robo.move_to([q1.tip_pos[0], q1.tip_pos[1], safe1], gripper=1, arm=1, step_clip=u, max_steps=2)
    if r.terminated or r.truncated:
        return
    q0 = robo.state(arm=0)
    dest = q0.place_point
    allowance = min(40, max(1, q0.steps_left-4))
    r = robo.move_to([dest[0], dest[1], q0.tip_pos[2]], gripper=-1, arm=0, step_clip=0.7*u, max_steps=allowance)
    if r.terminated or r.truncated:
        return
    left = q0.steps_left-r.steps_used
    if left > 0:
        robo.set_gripper(False, arm=0, steps=min(6, left))

run()
print(robo.state(arm=0))