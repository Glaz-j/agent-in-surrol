print('Translate', robo.move_to([goal[0],goal[1],g[2]+3.5*u], gripper=-1, step_clip=0.8*u, max_steps=6))
if not robo.done:
    print('Raise to goal', robo.move_to(goal.tolist(), gripper=-1, step_clip=0.4*u, max_steps=6))
print(robo.state())