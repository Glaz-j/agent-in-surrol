print(robo.move_to(goal.tolist(), gripper=-1, step_clip=0.4*u, max_steps=8))
print(robo.state())