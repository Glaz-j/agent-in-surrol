if not (r.terminated or r.truncated):
    r = robo.move_to(g1, gripper=1, arm=1, step_clip=0.5*u, max_steps=6)
if not (r.terminated or r.truncated):
    r = robo.set_gripper(True, arm=1, steps=3)
if not (r.terminated or r.truncated):
    r = robo.move_to([g1[0], g1[1], high], gripper=-1, arm=1, step_clip=0.7*u, max_steps=6)