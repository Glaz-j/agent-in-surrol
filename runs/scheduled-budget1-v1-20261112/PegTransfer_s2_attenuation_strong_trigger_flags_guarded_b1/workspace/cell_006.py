if grasp_ready and (not s.terminated) and (not s.truncated):
    print('Lift:', robo.move_to([float(g[0]), float(g[1]), high], gripper=-1, step_clip=0.7 * u, max_steps=8))