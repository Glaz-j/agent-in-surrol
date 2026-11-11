if ready:
    print('Close:', robo.set_gripper(True, steps=3))
    s = robo.state()
    if not (s.terminated or s.truncated):
        r = robo.move_to([float(g[0]), float(g[1]), high], gripper=-1, step_clip=0.7 * u, max_steps=8)
        print('Lift:', r)