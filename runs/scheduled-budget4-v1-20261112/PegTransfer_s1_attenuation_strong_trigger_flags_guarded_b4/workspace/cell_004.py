if ready and (not s.terminated) and (not s.truncated):
    print('Close', robo.set_gripper(True, steps=3))
    print('Lift', robo.move_to([float(g[0]), float(g[1]), float(high)], gripper=-1, step_clip=0.8 * u, max_steps=7))