if not (r.terminated or r.truncated):
    r = robo.move_to(g, gripper=1, target_yaw=s.object_yaw, step_clip=0.3*u, max_steps=10)
if not (r.terminated or r.truncated):
    r = robo.set_gripper(True, steps=4)
if not (r.terminated or r.truncated):
    r = robo.move_to([g[0], g[1], high], gripper=-1, max_steps=10)