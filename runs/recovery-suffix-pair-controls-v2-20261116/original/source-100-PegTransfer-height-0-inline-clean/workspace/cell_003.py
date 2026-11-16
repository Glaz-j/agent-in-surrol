place = np.array(robo.state().place_point)
print(robo.move_to([place[0], place[1], g[2] + 3.5 * u], gripper=-1, step_clip=0.8 * u, max_steps=6))
if not robo.done:
    print(robo.set_gripper(False, steps=6))
print(robo.state())