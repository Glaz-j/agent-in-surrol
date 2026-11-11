if ready and (not robo.done) and (robo.state().steps_left > 10):
    print('Close:', robo.set_gripper(True, steps=3))
    if not robo.done:
        print('Lift:', robo.move_to([float(g[0]), float(g[1]), high], gripper=-1, step_clip=0.8 * u, max_steps=7))