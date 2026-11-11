s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); high=g[2]+3.5*u
angle=s.object_yaw+math.pi
print('hover',robo.move_to([g[0],g[1],g[2]+2*u],1,target_yaw=angle,step_clip=u,max_steps=15))
print('descend',robo.move_to(g.tolist(),1,step_clip=0.4*u,max_steps=8))
print('close',robo.set_gripper(True,steps=4))
print('lift',robo.move_to([g[0],g[1],high],-1,step_clip=0.4*u,max_steps=11))
print('post lift',robo.state())