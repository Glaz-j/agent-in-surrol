p = robo.state().place_point
print(robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=max(1, min(40, 9 + 4, robo.state().steps_left - 4))))
if not robo.done:
    print(robo.set_gripper(False, steps=max(1, min(6, robo.state().steps_left))))
print(robo.state())