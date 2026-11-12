def run():
    s = robo.state()
    if s.terminated or s.truncated:
        return
    u = 0.01 * s.world_scale
    g = list(s.grasp_point)
    high = g[2] + 3.5*u
    r = robo.move_to([g[0], g[1], g[2]+2.5*u], gripper=1, target_yaw=s.object_yaw, step_clip=u, max_steps=15)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(g, gripper=1, target_yaw=s.object_yaw, step_clip=0.3*u, max_steps=10)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, steps=4)
    if r.terminated or r.truncated:
        return
    r = robo.move_to([g[0], g[1], high], gripper=-1, max_steps=10)
    if r.terminated or r.truncated:
        return
    q = robo.state()
    p = q.place_point
    allowance = min(40, max(1, q.steps_left-4))
    r = robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8*u, max_steps=allowance)
    if r.terminated or r.truncated:
        return
    left = q.steps_left-r.steps_used
    if left > 0:
        robo.set_gripper(False, steps=min(6, left))

run()
print(robo.state())