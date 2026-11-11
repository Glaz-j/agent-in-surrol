if not s.terminated and (not s.truncated):
    lift = robo.move_to([g[0], g[1], high], gripper=-1, step_clip=0.4 * u, max_steps=min(11, s.steps_left))
    print(lift)