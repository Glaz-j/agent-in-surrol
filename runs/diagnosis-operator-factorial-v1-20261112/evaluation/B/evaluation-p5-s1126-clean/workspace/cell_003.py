print('Transport', robo.move_to([dest[0], dest[1], high], gripper=-1, step_clip=0.8 * u, max_steps=max(1, min(40, robo.state().steps_left - 4))))
if not robo.done:
    print('Goal', robo.move_to(dest.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=8))
print(robo.state())