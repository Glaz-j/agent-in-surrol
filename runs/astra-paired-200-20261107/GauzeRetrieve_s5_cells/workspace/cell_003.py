print('Transport', robo.move_to([goal[0], goal[1], high], gripper=-1, step_clip=.8*u, max_steps=12))
if not robo.done:
    print('Goal', robo.move_to(goal.tolist(), gripper=-1, step_clip=.4*u, max_steps=8))
print(robo.state())