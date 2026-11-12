s = robo.state()
u = 0.01*s.world_scale
g = list(s.grasp_point)
goal = list(s.place_point)
high = g[2] + 3.5*u
active = not s.terminated and not s.truncated
if active:
    r = robo.move_to([g[0], g[1], g[2]+2.5*u], gripper=1, target_yaw=s.object_yaw, step_clip=0.8*u, max_steps=12)
    active = not r.terminated and not r.truncated
if active:
    r = robo.move_to(g, gripper=1, target_yaw=s.object_yaw, step_clip=0.3*u, max_steps=12)
    active = not r.terminated and not r.truncated
if active:
    r = robo.set_gripper(True, steps=4)
    active = not r.terminated and not r.truncated
if active:
    r = robo.move_to([g[0], g[1], high], gripper=-1, max_steps=12)
    active = not r.terminated and not r.truncated
if active:
    r = robo.move_to([goal[0], goal[1], high], gripper=-1, step_clip=0.8*u, max_steps=8)
    active = not r.terminated and not r.truncated
if active:
    current = robo.state()
    if current.holding and current.steps_left > 0:
        target = [current.tip_pos[i] + current.desired_goal[i] - current.achieved_goal[i] for i in range(3)]
        r = robo.move_to(target, gripper=-1, step_clip=0.4*u, max_steps=min(8, current.steps_left))