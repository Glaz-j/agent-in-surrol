s=robo.state(); g=np.array(s.grasp_point); u=.01*s.world_scale; high=g[2]+3.5*u
print('Complete hover',robo.move_to([g[0],g[1],g[2]+2.5*u],1,step_clip=u,max_steps=4))
print('Descend',robo.move_to(g.tolist(),1,step_clip=.4*u,max_steps=9))
print('Close',robo.set_gripper(True,steps=4))
print('Lift',robo.move_to([g[0],g[1],high],-1,step_clip=.5*u,max_steps=9))
print(robo.state())