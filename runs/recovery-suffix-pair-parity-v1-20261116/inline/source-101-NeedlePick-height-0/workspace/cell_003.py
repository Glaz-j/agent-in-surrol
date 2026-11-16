print('Carry to goal', robo.move_to(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=6))
print(robo.state())