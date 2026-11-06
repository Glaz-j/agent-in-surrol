print('transport',robo.move_to([goal[0],goal[1],high],gripper=-1,step_clip=.4*u,max_steps=9))
if not robo.done:
 print('goal alignment',robo.move_to(goal.tolist(),gripper=-1,max_steps=4))
print(robo.state())