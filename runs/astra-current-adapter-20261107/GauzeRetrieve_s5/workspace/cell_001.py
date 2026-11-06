s=robo.state(); print(s)
u=0.01*s.world_scale; g=np.array(s.grasp_point); goal=np.array(s.place_point); high=g[2]+3.5*u
print('hover',robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,step_clip=0.8*u,max_steps=12))
print('descend',robo.move_to(g.tolist(),gripper=1,step_clip=0.3*u,max_steps=12))
print('close',robo.set_gripper(True,steps=4))
print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=12))
print(robo.state())