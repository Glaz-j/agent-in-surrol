print('Transport', robo.move_to([goal[0], goal[1], high], gripper=-1, step_clip=0.8 * u, max_steps=max(1, min(40, robo.state().steps_left - 4))))
print(robo.state())