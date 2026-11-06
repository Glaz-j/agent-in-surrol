if robo.state().holding:
 print('transport',robo.move_to([goal[0],goal[1],high],gripper=-1,step_clip=.8*u,max_steps=9))
 if not robo.done:
  print('goal',robo.move_to(goal.tolist(),gripper=-1,step_clip=.4*u,max_steps=6))
 print('final',robo.state())