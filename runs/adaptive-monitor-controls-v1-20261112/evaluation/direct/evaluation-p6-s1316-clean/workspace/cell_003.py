if not (r.terminated or r.truncated):
    r = robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8*u, max_steps=10)
if not (r.terminated or r.truncated):
    r = robo.set_gripper(False, steps=6)