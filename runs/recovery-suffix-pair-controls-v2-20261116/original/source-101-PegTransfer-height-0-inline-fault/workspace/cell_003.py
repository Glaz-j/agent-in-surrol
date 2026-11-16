p = np.array(robo.state().place_point)
print('Transport', robo.move_to([p[0], p[1], g[2] + 3.5 * u], gripper=-1, step_clip=0.8 * u, max_steps=10))
if not robo.done:
    print('Release', robo.set_gripper(False, steps=6))
print(robo.state())