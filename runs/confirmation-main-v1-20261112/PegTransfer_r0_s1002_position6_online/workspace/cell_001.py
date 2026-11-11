s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); p=np.array(s.place_point); high=g[2]+3.5*u
yaw=s.object_yaw
print('Plan: hover/align ~9, descend ~9, close 4, lift ~9, translate ~5, release 6 = ~42 steps; high',high)
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=0.8*u,max_steps=12))