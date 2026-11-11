if not s.terminated and (not s.truncated):
    print('Lift:', robo.move_to([float(g[0]), float(g[1]), high], gripper=-1, max_steps=min(11, s.steps_left)))