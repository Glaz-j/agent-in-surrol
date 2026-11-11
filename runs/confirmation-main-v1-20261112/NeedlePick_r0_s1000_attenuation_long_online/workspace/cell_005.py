print('Deliver',robo.move_to(goal.tolist(),gripper=-1,step_clip=u,max_steps=4))
print(robo.state())