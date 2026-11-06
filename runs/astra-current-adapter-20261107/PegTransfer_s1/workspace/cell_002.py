r=robo.move_to(g.tolist(),gripper=1,target_yaw=ang,step_clip=.3*u,max_steps=10); print('descend',r)
if r.reached:
 print('close',robo.set_gripper(True,steps=4))
 print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=11))
 print('after lift',robo.state())