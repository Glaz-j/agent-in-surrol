s = robo.state()
u = 0.01*s.world_scale
g = list(s.grasp_point)
dest = list(s.place_point)
high = g[2] + 3.5*u
active = not s.terminated and not s.truncated
if active:
    r = robo.move_to([g[0], g[1], g[2]+2.5*u], gripper=1, step_clip=0.8*u, max_steps=12)
    active = not r.terminated and not r.truncated
if active:
    r = robo.move_to(g, gripper=1, step_clip=0.3*u, max_steps=12)
    active = not r.terminated and not r.truncated
if active:
    r = robo.set_gripper(True, steps=4)
    active = not r.terminated and not r.truncated
if active:
    r = robo.move_to([g[0], g[1], high], gripper=-1, max_steps=12)
    active = not r.terminated and not r.truncated
if active:
    r = robo.move_to([dest[0], dest[1], high], gripper=-1, step_clip=0.8*u, max_steps=10)
    active = not r.terminated and not r.truncated
if active:
    r = robo.move_to(dest, gripper=-1, step_clip=0.4*u, max_steps=8)