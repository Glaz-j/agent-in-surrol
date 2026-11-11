if ready and (not (s.terminated or s.truncated)):
    print('Close:', robo.set_gripper(True, steps=4))
    s = robo.state()
    if not (s.terminated or s.truncated):
        print('Lift:', robo.move_to([float(g[0]), float(g[1]), high], gripper=-1, step_clip=0.8 * u, max_steps=8))