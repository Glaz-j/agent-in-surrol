m=robo.move_to(g.tolist(),gripper=1,target_yaw=yaw,step_clip=0.3*u,max_steps=11); print('descend',m)
if m.reached and not robo.done:
 print('close',robo.set_gripper(True,steps=4))
 print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=11))
 print('lift state',robo.state())