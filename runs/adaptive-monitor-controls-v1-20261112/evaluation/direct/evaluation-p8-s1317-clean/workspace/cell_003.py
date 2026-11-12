if not (r.terminated or r.truncated):
    r = robo.move_to([g1[0], handoff_y, high], gripper=-1, arm=1, step_clip=0.7*u, max_steps=8)