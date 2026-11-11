if approach_ok and (not s.terminated) and (not s.truncated):
    print('Lift:', robo.move_to([float(g[0]), float(g[1]), high], gripper=-1, step_clip=0.52 * u, max_steps=min(9, s.steps_left)))