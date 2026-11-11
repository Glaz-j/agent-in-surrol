if approach_ok and (not s.terminated) and (not s.truncated):
    print('Lift:', robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.8 * u, max_steps=min(7, s.steps_left)))