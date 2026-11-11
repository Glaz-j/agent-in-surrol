if approach_ok and (not s.terminated) and (not s.truncated):
    print('Lift:', robo.move_to([g[0], g[1], high], gripper=-1, step_clip=0.52 * u, max_steps=min(10, s.steps_left)))