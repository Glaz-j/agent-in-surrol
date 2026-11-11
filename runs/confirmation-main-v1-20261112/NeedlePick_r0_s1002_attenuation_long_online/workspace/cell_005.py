print('Deliver', robo.move_to(goal.tolist(), gripper=-1, step_clip=0.04, max_steps=4))
print(robo.state())