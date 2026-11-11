if not s.terminated and (not s.truncated):
    print(robo.move_to([g[0], g[1], high], gripper=-1, step_clip=0.6 * u, max_steps=min(9, s.steps_left)))