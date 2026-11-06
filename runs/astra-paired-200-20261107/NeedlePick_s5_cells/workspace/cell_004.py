print(robo.move_to(goal.tolist(), gripper=-1, step_clip=.4*u, max_steps=5))
print(robo.state())