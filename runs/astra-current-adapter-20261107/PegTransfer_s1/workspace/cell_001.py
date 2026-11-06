s=robo.state(); print(s)
u=.01*s.world_scale; g=np.array(s.grasp_point); high=g[2]+3.5*u
ang=s.object_yaw+math.pi
r=robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=ang,step_clip=.8*u,max_steps=18)
print('hover',r)